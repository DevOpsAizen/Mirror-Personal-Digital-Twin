from pathlib import Path
import os
import logging

logger = logging.getLogger("LLMClass")

class BaseLLM:
    """Abstract base class for Large Language Models."""
    def load(self):
        """Loads the model using the given model name."""
        raise NotImplementedError("Subclasses should implement this method.")
    
    def unload(self):
        """Unloads the model and frees up associated resources."""
        raise NotImplementedError("Subclasses should implement this method.")

    def invoke(self, prompt: str, image_paths: list[str] = None, temperature: float = 1.0) -> str:
        """Processes a prompt with optional images and returns the full response."""
        raise NotImplementedError("Subclasses should implement this method.")
    
    def stream(self, prompt: str, image_paths: list[str] = None, temperature: float = 1.0):
        """Processes a prompt with optional images and yields the response stream."""
        raise NotImplementedError("Subclasses should implement this method.")
    
    @staticmethod
    def get_image_bytes(path: str):
        """Returns image bytes for an image path, handles GIFs by taking the first frame."""
        from PIL import Image, ImageFile
        import io

        IMG_THUMBNAIL = (2048, 2048)
        jpeg_quality = 80
        MAX_IMAGE_SIZE = 50_000_000  # 50 megapixels
        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_SIZE
        ImageFile.LOAD_TRUNCATED_IMAGES = True

        img = None
        try:
            if Path(path).suffix.lower() == ".gif":
                with Image.open(path) as gif_img:
                    gif_img.seek(0)
                    img = gif_img.copy()
            else:
                img = Image.open(path)
            
            if img is None: raise ValueError("Image object is None.")
            if img.mode != 'RGB': img = img.convert('RGB')
            
            img.thumbnail(IMG_THUMBNAIL, Image.Resampling.LANCZOS)
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=jpeg_quality, optimize=True)
            return buffer.getvalue()
        
        except Exception as e:
            return None
        finally:
            if img: img.close()

    @staticmethod
    def _build_image_prompt(prompt: str, valid_file_names: list[str], attached_image_path: str = None) -> str:
        """Helper to append image references to the text prompt."""
        if not valid_file_names:
            return prompt
            
        source_info = ""
        i = 1
        for name in valid_file_names:
            if attached_image_path:
                # Attached image goes last
                if name == Path(attached_image_path).name and i == len(valid_file_names):
                    source_info += f"\n<User Attached Image: {name}>"
                else:
                    source_info += f"\n<Image Result {i}: {name}>"
                    i += 1
            else:
                source_info += f"\n<Image {i}: {name}>"
                i += 1
            
        final_prompt = (
            f"{prompt}\n\n"
            f"The following images are provided:{source_info}\n\n"
        )
        return final_prompt

class LMStudioLLM(BaseLLM):
    def __init__(self, model_name):
        import lmstudio as lms
        self.model_name = model_name
        self.model = None
        self.vision = None
        self.loaded = False

    def load(self):
        logger.info(f"Loading LM Studio model: {self.model_name}")
        try:
            import lmstudio as lms
            self.model = lms.llm(self.model_name)
            self.vision = self.model.get_info().vision
            if self.vision:
                logger.info(f"Model has vision support.")
            else:
                logger.info(f"Model does not have vision support.")
            self.loaded = True
            logger.info("LM Studio model loaded.")
            return True
        except Exception as e:
            logger.error(f"LM Studio Load rror: {e}")
            return False

    def unload(self):
        # LM Studio library might not expose explicit unload, 
        # but releasing the object usually helps.
        if self.model:
            self.model.unload()
        self.loaded = False
        logger.info("LM Studio model unloaded.")

    def prepare_chat(self, prompt: str, image_paths: list[str], attached_image_path: str = None):
        """Helper to create a Chat object if images are provided."""
        if not image_paths and not attached_image_path:
            return prompt, []

        if attached_image_path:
            image_paths.append(attached_image_path)

        import lmstudio as lms
        import tempfile

        image_handles = []
        valid_file_names = []
        temp_files_to_delete = []

        for path in image_paths:
            if not os.path.exists(path):
                continue
                
            image_bytes = self.get_image_bytes(path)
            if not image_bytes:
                continue

            tmp_path = None
            try:
                # LM Studio needs a file on disk
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                    f.write(image_bytes)
                    tmp_path = f.name
                    f.flush()
                
                image_handles.append(lms.prepare_image(tmp_path))
                valid_file_names.append(os.path.basename(path))
                temp_files_to_delete.append(tmp_path)
            except Exception as e:
                logger.error(f"Temp file error for {path}: {e}", logger.info_callback)
                if tmp_path and os.path.exists(tmp_path):
                    os.remove(tmp_path)

        final_prompt = self._build_image_prompt(prompt, valid_file_names, attached_image_path)
        
        chat = lms.Chat()
        chat.add_user_message(final_prompt, images=image_handles)
        return chat, temp_files_to_delete

    def _cleanup_temp_files(self, temp_files: list[str]):
        for f_path in temp_files:
            try:
                if os.path.exists(f_path):
                    os.remove(f_path)
            except: pass

    def invoke(self, prompt, image_paths=[], attached_image_path=None, temperature=1.0):
        try:
            chat_input, temp_files = self.prepare_chat(prompt, image_paths, attached_image_path)
            response = self.model.respond(chat_input, config={"temperature": temperature})
            return response.content
        except Exception as e:
            logger.error(f"LM Studio Invoke Error: {e}")
            return None
        finally:
            if temp_files:
                import time
                time.sleep(0.1)
                self._cleanup_temp_files(temp_files)
    
    def stream(self, prompt, image_paths=[], attached_image_path=None, temperature=1.0):
        try:
            chat_input, temp_files = self.prepare_chat(prompt, image_paths, attached_image_path)
            for fragment in self.model.respond_stream(chat_input, config={"temperature": temperature}):
                yield fragment.content
        except Exception as e:
            logger.error(f"LM Studio Stream Error: {e}")
            return None
        finally:
            if temp_files:
                import time
                time.sleep(0.1)
                self._cleanup_temp_files(temp_files)

NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL = "minimaxai/minimax-m3.1-flash"
AICREDITS_MODEL = "deepseek/deepseek-v4.1-flash"
DEFAULT_MODELS = {"NVIDIA NIM": NVIDIA_MODEL, "AICredits": AICREDITS_MODEL}
PROVIDERS = {
    "AICredits": ("https://api.aicredits.in/v1", "SecondBrain-AICredits", "AICREDITS_API_KEY"),
    "NVIDIA NIM": (NVIDIA_URL, "SecondBrain-NVIDIA", "NVIDIA_API_KEY"),
    "OpenAI": ("https://api.openai.com/v1", "SecondBrain", "OPENAI_API_KEY"),
}


class LLMError(RuntimeError):
    """Only safe, user-facing messages may leave the API adapter."""


def validate_endpoint(provider, url):
    # Never send a saved provider credential to an unrelated host.
    if provider not in PROVIDERS or url.strip().rstrip("/") != PROVIDERS[provider][0]:
        raise LLMError("Check the provider and Base URL in Settings.")


def save_api_key(provider, key):
    import keyring
    _, service, name = PROVIDERS[provider]
    keyring.set_password(service, name, key)


def request_error(exc):
    import openai
    status = getattr(exc, "status_code", None)
    if status == 401:
        return LLMError("Invalid or expired API key. Update it in Settings.")
    if status == 402:
        return LLMError("Insufficient API credits. Check your provider balance or spending limit.")
    if status == 403:
        return LLMError("Access denied. Check the API key and model permissions.")
    if status == 429:
        return LLMError("Rate limit or quota reached. Wait and retry, or check your quota.")
    if status in (400, 404, 422):
        return LLMError("Request rejected. Check Model ID, input size and image support.")
    if isinstance(exc, openai.APITimeoutError):
        return LLMError("The AI request timed out. Please retry.")
    if isinstance(exc, openai.APIConnectionError):
        return LLMError("Cannot connect to the AI provider. Check your connection and Base URL.")
    return LLMError("AI request failed. Check provider availability and retry.")


class OpenAILLM(BaseLLM):
    def __init__(self, model_name, api_key=None, *, provider="OpenAI", base_url=None):
        self.provider = provider
        self.base_url = base_url or PROVIDERS[provider][0]
        self.model_name = model_name.strip()
        self.api_key = api_key
        self.client = None
        self.loaded = False
        self.load_error = ""
        self.vision = any(word in self.model_name.lower() for word in
                          (NVIDIA_MODEL, AICREDITS_MODEL, "vision", "gpt-4o", "gpt-5", "gpt-4.1", "o3", "turbo"))

    def load(self):
        import openai
        import keyring
        self.unload()
        try:
            validate_endpoint(self.provider, self.base_url)
            if not self.model_name:
                raise LLMError("Enter a Model ID in Settings.")
            url, service, name = PROVIDERS[self.provider]
            key = self.api_key or os.getenv(name) or keyring.get_password(service, name)
            if not key or not key.strip():
                raise LLMError(f"Enter an API key in Settings or set {name}.")
            self.client = openai.OpenAI(api_key=key.strip(), base_url=url,
                                        timeout=240 if self.provider == "NVIDIA NIM" else 90,
                                        max_retries=0 if self.provider in DEFAULT_MODELS else 1,
                                        http_client=openai.DefaultHttpxClient(follow_redirects=False))
            self.loaded = True
            self.load_error = ""
            return True
        except LLMError as exc:
            self.load_error = str(exc)
        except Exception:
            self.load_error = "Could not initialize the AI client. Check Windows Credential Manager."
        logger.warning(self.load_error)
        return False

    def unload(self):
        self.loaded = False
        if self.client:
            self.client.close()
            self.client = None


    def prepare_chat(self, prompt: str, image_paths: list[str], attached_image_path: str = None):
        image_paths = list(image_paths or [])
        if not image_paths and not attached_image_path:
            return [{"role": "user", "content": prompt}]

        if attached_image_path:
            image_paths.append(attached_image_path)
        
        import base64
        content_list = []
        valid_file_names = []
        input_images = []

        for path in image_paths:
            if not os.path.exists(path): continue
            
            image_bytes = self.get_image_bytes(path)
            if not image_bytes: continue

            try:
                base64_image = base64.b64encode(image_bytes).decode("utf-8")
                input_images.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                })
                valid_file_names.append(os.path.basename(path))
            except: pass

        final_prompt = self._build_image_prompt(prompt, valid_file_names)
        content_list.append({"type": "text", "text": final_prompt})
        content_list.extend(input_images)
        
        return [{"role": "user", "content": content_list}]

    def _complete(self, prompt, image_paths, attached_image_path, temperature, stream):
        if not self.loaded:
            raise LLMError(self.load_error or "Load the LLM in Settings.")
        messages = self.prepare_chat(prompt, image_paths, attached_image_path)
        try:
            response = self.client.chat.completions.create(
                model=self.model_name, messages=messages, temperature=temperature, stream=stream,
                extra_headers={"Accept": "text/event-stream" if stream else "application/json"},
            )
            if stream:
                with response:
                    for chunk in response:
                        if chunk.choices:
                            text = getattr(chunk.choices[0].delta, "content", None)
                            if text:
                                yield text
            elif response.choices and response.choices[0].message.content:
                yield response.choices[0].message.content
        except Exception as exc:
            raise request_error(exc) from None

    def invoke(self, prompt, image_paths=None, attached_image_path=None, temperature=1.0):
        text = "".join(self._complete(prompt, image_paths, attached_image_path, temperature, False))
        if not text.strip():
            raise LLMError("The provider returned an empty response. Please retry.")
        return text

    def stream(self, prompt, image_paths=None, attached_image_path=None, temperature=1.0):
        received = False
        for text in self._complete(prompt, image_paths, attached_image_path, temperature, True):
            received = received or bool(text.strip())
            yield text
        if not received:
            raise LLMError("The provider returned an empty response. Please retry.")

# معماری سیستم (System Architecture)

این سند ساختار نرم‌افزاری، لایه‌های مسئولیت، نحوه ارتباط اجزا در زمان راه‌اندازی و زمان اجرای درخواست، و همچنین معماری کانتینر پروژه **Serve API** را تشریح می‌کند.

---

## ۱. دیدگاه کلی معماری

پروژه **Serve API** با الگوی **معماری لایه‌ای ماژولار (Modular Layered Architecture)** و **تزریق وابستگی (Dependency Injection)** طراحی شده است تا منطق HTTP/OpenAPI از چرخه حیات موتور استنتاج (`vLLM`) و لایه زمان اجرای توزیع‌شده (`Ray Serve`) جدا بماند.

اصول محوری این معماری عبارت‌اند از:

1. **ساخت اپلیکیشن وب داخل Replica:** نمونه `FastAPI` و موتور `VLLMService` به‌جای فرآیند Driver، داخل متد `__init__` کلاس `QwenVLLMDeployment` روی هر Replica ساخته می‌شوند تا از مشکلات سریال‌سازی `cloudpickle` جلوگیری شود.
2. **جداسازی اسکیماها از منطق استنتاج:** مدل‌های ورودی و خروجی Pydantic در پکیج `models/` از لایه مسیرها (`routes/`) و سرویس استنتاج (`services/`) مستقل هستند.
3. **پیکربندی متمرکز و محیط‌محور:** تمام پارامترهای برنامه، مدل، vLLM و Ray Serve در `config.py` متمرکز شده و از طریق متغیرهای محیطی قابل بازنویسی هستند.
4. **استنتاج غیرهمگام (Async Inference):** پردازش درخواست‌ها بدون مسدودکردن Event Loop و از طریق `AsyncLLMEngine` در vLLM انجام می‌شود.

---

## ۲. نمودار اجزای سیستم

```mermaid
flowchart TB
    Client["کلاینت (curl / OpenAI SDK / Swagger UI)"]

    subgraph RayServe["Ray Serve Runtime (main.py / RayService)"]
        Proxy["Ray Serve HTTP Proxy (0.0.0.0:8000)"]

        subgraph Replica["QwenVLLMDeployment (ASGIAppReplicaWrapper)"]
            FastAPIApp["FastAPI App (create_app)"]
            AppState["app.state (settings, vllm_service)"]

            subgraph Routes["لایه مسیریابی (routes/)"]
                HealthRouter["health_router (/ , /health)"]
                InferenceRouter["inference_router (/v1/models, /generate, /v1/completions, /v1/chat/completions)"]
                Deps["dependencies.py (get_app_settings, get_vllm_service)"]
            end

            Models["لایه اسکیما (models/* - Pydantic)"]
            Service["لایه سرویس (VLLMService)"]
            Tokenizer["HuggingFace AutoTokenizer"]
            Engine["vLLM AsyncLLMEngine"]
        end
    end

    Config["پیکربندی محیطی (config.py - Settings)"]

    Client -->|HTTP / JSON| Proxy
    Proxy -->|ASGI| FastAPIApp
    Config --> Replica
    Config --> FastAPIApp
    FastAPIApp --> Routes
    FastAPIApp --- AppState
    Routes -->|Validation / Serialization| Models
    Deps -->|Read| AppState
    HealthRouter --> Deps
    InferenceRouter --> Deps
    InferenceRouter --> Service
    Service --> Tokenizer
    Service --> Engine
```

---

## ۳. تشریح لایه‌ها و ماژول‌ها

### ۳.۱. نقطه ورود و Deployment (`main.py` و `deployments/`)

- **[main.py](../main.py):** نقطه ورود اجرای محلی است. تنظیمات را با `get_settings()` می‌خواند، سرور HTTP سرویس Ray Serve را روی `settings.host` و `settings.port` بالا می‌آورد (`serve.start`) و سپس گراف بایندشده `entrypoint` را با `serve.run(entrypoint, blocking=True)` اجرا می‌کند.
- **[deployments/qwen_deployment.py](../deployments/qwen_deployment.py):**
  - در سطح ماژول `_settings = get_settings()` خوانده می‌شود تا مقادیر دکوراتور `@serve.deployment` شامل `name`، `num_replicas` و `ray_actor_options` (`num_cpus` و `num_gpus`) تنظیم شوند.
  - کلاس `QwenVLLMDeployment` از `ray.serve._private.http_util.ASGIAppReplicaWrapper` ارث‌بری می‌کند و صفت `__fastapi_docs_path__ = "/docs"` را برای سازگاری با مستندات Swagger در Ray Serve تعریف می‌نماید.
  - در `__init__`، یک نمونه `Settings` گرفته شده، `VLLMService(settings)` راه‌اندازی می‌شود، `create_app(settings=settings, vllm_service=self.vllm_service)` نمونه FastAPI را می‌سازد و با `super().__init__(app)` به رپر ASGI تحویل داده می‌شود.
  - در انتها `entrypoint = QwenVLLMDeployment.bind()` به‌عنوان نقطه ورود Ray Serve (`main:entrypoint` یا `deployments:entrypoint`) صادر می‌شود.

### ۳.۲. کارخانه اپلیکیشن (`app.py`)

- **[app.py](../app.py):** تابع `create_app(settings=None, vllm_service=None) -> FastAPI` یک نمونه `FastAPI` را با عنوان، نسخه، توضیحات و مسیرهای مستندات (`/docs`، `/redoc`، `/openapi.json`) می‌سازد.
- مقادیر `settings` و در صورت پاس‌داده‌شدن `vllm_service` را در `app.state` ذخیره می‌کند تا بدون متغیرهای سراسری (Global Mutable State) در اختیار مسیرها قرار گیرند.
- روترهای `health_router` و `inference_router` را به اپلیکیشن متصل می‌کند.

### ۳.۳. لایه پیکربندی (`config.py`)

- **[config.py](../config.py):** کلاس `Settings` مبتنی بر `pydantic.BaseModel` تمام تنظیمات برنامه، موتور vLLM و منابع Ray Serve را با اعتبارسنجی عددی (`Field(ge=..., le=..., gt=...)`) تعریف می‌کند.
- متد `Settings.from_env()` مقادیر را از متغیرهای محیطی می‌خواند و تابع کمکی `_env_bool` رشته‌های `1`، `true`، `yes` و `on` را به مقدار بولی `True` تبدیل می‌کند.
- تابع `get_settings()` با دکوراتور `@lru_cache` کش می‌شود تا از خواندن و ساخت مکرر شیء تنظیمات جلوگیری شود.

### ۳.۴. لایه مسیرها و تزریق وابستگی (`routes/`)

- **[routes/dependencies.py](../routes/dependencies.py):**
  - `get_app_settings(request)`: تنظیمات را از `request.app.state.settings` می‌خواند و در صورت نبود آن به `get_settings()` برمی‌گردد.
  - `get_vllm_service(request)`: سرویس `vllm_service` را از `request.app.state.vllm_service` می‌خواند. اگر سرویس هنوز مقداردهی نشده باشد، خطای `HTTP 503 Service Unavailable` با پیام `"Inference engine is not initialized"` برمی‌گرداند.
- **[routes/health.py](../routes/health.py):** مسیرهای `GET /` و `GET /health` را پیاده‌سازی می‌کند و وضعیت `ok` به همراه `model_id` فعال را برمی‌گرداند.
- **[routes/inference.py](../routes/inference.py):** چهار مسیر استنتاج و فهرست مدل را تعریف می‌کند:
  - `GET /v1/models`
  - `POST /generate`
  - `POST /v1/completions`
  - `POST /v1/chat/completions`

### ۳.۵. لایه مدل‌های داده (`models/`)

تمام قراردادهای ورودی و خروجی در این پکیج با Pydantic تعریف شده‌اند:

- **[models/generate_request.py](../models/generate_request.py):** `GenerateRequest` برای مسیر ساده `/generate`.
- **[models/completion_request.py](../models/completion_request.py):** `CompletionRequest` برای `/v1/completions` با پشتیبانی از `prompt` رشته‌ای یا لیست رشته‌ها و ولیدیتور `validate_prompt_not_empty` برای رد کردن لیست خالی.
- **[models/chat_completion_request.py](../models/chat_completion_request.py):** `ChatMessage` و `ChatCompletionRequest` برای `/v1/chat/completions`.
- **[models/responses.py](../models/responses.py):** مدل‌های پاسخ شامل `HealthResponse`، `ModelCard`، `ModelListResponse`، `GenerateResponse`، `UsageInfo`، `CompletionChoice`، `CompletionResponse`، `ChatResponseMessage`، `ChatCompletionChoice` و `ChatCompletionResponse`.

### ۳.۶. لایه سرویس استنتاج (`services/vllm_service.py`)

- **[services/vllm_service.py](../services/vllm_service.py):** کلاس `VLLMService` واسط واحد بین API و کتابخانه‌های `transformers` و `vllm` است:
  - در `__init__`: توکنایزر را از HuggingFace (`AutoTokenizer.from_pretrained`) و موتور را از طریق `AsyncLLMEngine.from_engine_args(AsyncEngineArgs(...))` با پارامترهای `model`، `dtype`، `enforce_eager` و `max_model_len` بارگذاری می‌کند.
  - متد داخلی `_run_vllm`: یک `request_id` یکتا (`uuid.uuid4()`) می‌سازد، خروجی‌های استریم `self.engine.generate` را پیمایش کرده و آخرین `RequestOutput` را استخراج می‌کند. در صورت نبود خروجی، `RuntimeError("vLLM engine produced no output")` پرتاب می‌کند.
  - متد `_build_usage`: تعداد توکن‌های پرامپت (`prompt_token_ids`) و توکن‌های تولیدشده (`choice.token_ids`) را شمارش و در قالب `UsageInfo` محاسبه می‌کند.
  - متدهای `list_models`، `generate`، `complete` و `chat_complete`: هرکدام درخواست متناظر را به `SamplingParams` و پاسخ تایپ‌شده تبدیل می‌کنند. در `chat_complete` پیام‌ها با `self.tokenizer.apply_chat_template(..., tokenize=False, add_generation_prompt=True)` به پرامپت متنی مدل تبدیل می‌شوند.

---

## ۴. چرخه راه‌اندازی و پردازش درخواست

### ۴.۱. توالی راه‌اندازی Replica

```mermaid
sequenceDiagram
    participant Runner as main.py / RayService
    participant Ray as Ray Serve Controller
    participant Dep as QwenVLLMDeployment
    participant VLLM as VLLMService
    participant App as create_app (FastAPI)

    Runner->>Ray: serve.run(entrypoint)
    Ray->>Dep: ایجاد Actor و فراخوانی __init__()
    Dep->>Dep: settings = get_settings()
    Dep->>VLLM: VLLMService(settings)
    VLLM->>VLLM: AutoTokenizer.from_pretrained(model_id)
    VLLM->>VLLM: AsyncLLMEngine.from_engine_args(...)
    Dep->>App: create_app(settings, vllm_service)
    App-->>Dep: نمونه FastAPI با app.state تنظیم‌شده
    Dep->>Dep: super().__init__(app) [ASGIAppReplicaWrapper]
    Dep-->>Ray: Replica آماده دریافت ترافیک HTTP
```

### ۴.۲. توالی اجرای یک درخواست `POST /v1/chat/completions`

```mermaid
sequenceDiagram
    participant C as کلاینت
    participant R as inference.py (Router)
    participant D as dependencies.py
    participant S as VLLMService
    participant T as AutoTokenizer
    participant E as AsyncLLMEngine

    C->>R: POST /v1/chat/completions (JSON)
    R->>R: اعتبارسنجی با ChatCompletionRequest
    R->>D: Depends(get_vllm_service)
    D-->>R: request.app.state.vllm_service
    R->>S: await service.chat_complete(payload)
    S->>T: apply_chat_template(messages, add_generation_prompt=True)
    T-->>S: formatted_prompt
    S->>E: engine.generate(formatted_prompt, SamplingParams, request_id)
    loop دریافت خروجی‌های میانی
        E-->>S: RequestOutput
    end
    S->>S: محاسبه UsageInfo و ساخت ChatCompletionResponse
    S-->>R: ChatCompletionResponse
    R-->>C: HTTP 200 OK (JSON)
```

---

## ۵. معماری کانتینر (Container Architecture)

فایل [Dockerfile](../Dockerfile) بر پایه الگوی **Multi-stage Build** طراحی شده است:

1. **مرحله اول (`deps`):**
   - تصویر پایه: `rayproject/ray:2.44.1-py311-cpu`
   - ابزار `uv` با نسخه مشخص `0.7.9` از `ghcr.io/astral-sh/uv:0.7.9` کپی می‌شود.
   - فایل‌های `pyproject.toml` و `uv.lock` به‌صورت `--mount=type=bind` در دسترس قرار می‌گیرند تا بدون کپی کد پروژه و با استفاده از کش `uv` (`/root/.cache/uv`)، محیط مجازی مستقل در `/opt/venv` با دستور `uv sync --frozen --no-dev --no-install-project` ساخته شود.
2. **مرحله دوم (`runtime`):**
   - تصویر پایه: `rayproject/ray:2.44.1-py311-cpu`
   - کتابخانه سیستم‌عاملی `libnuma1` (مورد نیاز کرنل‌های CPU در vLLM)، `vim` و `tini` نصب می‌شوند.
   - محیط مجازی `/opt/venv` و سورس برنامه در `/app` با مالکیت `1000:100` (`ray:users`) کپی می‌شوند.
   - متغیرهای محیطی حیاتی برای پایداری و کارایی vLLM روی CPU تنظیم می‌شوند:
     - `TORCH_COMPILE_DISABLE="1"`
     - `VLLM_TARGET_DEVICE="cpu"`
     - `VLLM_CPU_KVCACHE_SPACE="2"`
     - `VLLM_CPU_OMP_THREADS_BIND="nobind"`
   - اجرا با کاربر غیرروت `USER ray` انجام می‌شود.
   - پورت‌های `8000` (API)، `6379` (Ray GCS)، `8265` (Ray Dashboard) و `10001` (Ray Client) با `EXPOSE` اعلام می‌شوند.
   - نقطه ورود `ENTRYPOINT ["tini", "--", "python", "main.py"]` برای مدیریت صحیح سیگنال‌ها و جلوگیری از فرآیندهای Zombie استفاده شده است.

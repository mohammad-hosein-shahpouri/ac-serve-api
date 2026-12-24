# Serve API

سرویس استنتاج مدل‌های زبانی بزرگ (LLM Inference API) سازگار با استاندارد OpenAI، ساخته‌شده با **FastAPI**، **Ray Serve** و **vLLM (نسخه CPU)** که به‌صورت پیش‌فرض مدل `Qwen/Qwen2.5-0.5B-Instruct` را ارائه می‌دهد.

این مستند شامل معرفی ساختار پروژه، **معماری سیستم**، **روند پیاده‌سازی**، **تصمیمات فنی (ADRs)**، **مرجع API و پیکربندی** و **راهنمای اجرا و استقرار** است. برای مطالعه مجزا و عمیق‌تر هر بخش می‌توانید به پوشه [`docs/`](docs/README.md) نیز مراجعه کنید.

---

## فهرست مطالب

- [پشته فناوری و نسخه وابستگی‌ها](#پشته-فناوری-و-نسخه-وابستگیها)
- [ساختار مخزن](#ساختار-مخزن)
- [معماری سیستم](#معماری-سیستم)
- [روند پیاده‌سازی و تکامل پروژه](#روند-پیادهسازی-و-تکامل-پروژه)
- [تصمیمات فنی (ADRs)](#تصمیمات-فنی-adrs)
- [پیکربندی و متغیرهای محیطی](#پیکربندی-و-متغیرهای-محیطی)
- [مرجع API](#مرجع-api)
- [اجرا، کانتینر و استقرار](#اجرا-کانتینر-و-استقرار)

---

## پشته فناوری و نسخه وابستگی‌ها

| جزء | فناوری / نسخه قفل‌شده (`uv.lock`) | نقش در سیستم |
| --- | --- | --- |
| زبان و محیط اجرا | Python `3.11` (`>=3.11,<3.12`) روی `linux/x86_64` | بستر اجرای موتور استنتاج و وب‌سرویس |
| مدیریت بسته | `uv` (`0.7.9` در تصویر Docker) | مدیریت محیط مجازی و قفل قطعی وابستگی‌ها |
| لایه وب و OpenAPI | FastAPI `0.141.1` (`>=0.115.0,<0.142.0`) | مسیریابی HTTP، مستندات Swagger/ReDoc و تزریق وابستگی |
| اعتبارسنجی و تنظیمات | Pydantic `2.14.4` (`>=2.10.0`) | اعتبارسنجی اسکیماهای ورودی/خروجی و تنظیمات محیطی |
| سروینگ توزیع‌شده | Ray Serve `2.44.1` (`ray[serve]==2.44.1`) | مدیریت Replicaها، تخصیص منابع و پروکسی ASGI |
| موتور استنتاج | vLLM `0.17.1+cpu` + PyTorch `2.10.0+cpu` | اجرای غیرهمگام `AsyncLLMEngine` و KV Cache روی CPU |
| توکنایزر | Transformers `4.57.6` (`>=4.46.0`) | بارگذاری `AutoTokenizer` و اعمال `chat_template` |
| کانتینر و CI/CD | Docker (`rayproject/ray:2.44.1-py311-cpu`)، Docker Bake، GitHub Actions | بیلد چندمرحله‌ای و انتشار خودکار در `ghcr.io` |

---

## ساختار مخزن

```text
.
├── .github/workflows/
│   └── docker-publish.yml          # پایپ‌لاین GitHub Actions برای بیلد و انتشار در GHCR
├── docs/                           # مستندات تفکیک‌شده پروژه
│   ├── README.md                   # نمای کلی مستندات
│   ├── architecture.md             # تشریح جزئیات معماری سیستم
│   ├── implementation-process.md   # روند پیاده‌سازی و تکامل مخزن
│   ├── technical-decisions.md      # تصمیمات فنی و ADRها
│   └── api-and-operations.md       # مرجع API، تنظیمات و عملیات
├── deployments/
│   ├── __init__.py
│   └── qwen_deployment.py          # تعریف Deployment در Ray Serve با ASGIAppReplicaWrapper
├── models/
│   ├── __init__.py
│   ├── chat_completion_request.py  # اسکیمای درخواست /v1/chat/completions
│   ├── completion_request.py       # اسکیمای درخواست /v1/completions
│   ├── generate_request.py         # اسکیمای درخواست /generate
│   └── responses.py                # اسکیماهای پاسخ OpenAI و سلامت سرویس
├── routes/
│   ├── __init__.py
│   ├── dependencies.py             # توابع Dependency Injection از app.state
│   ├── health.py                   # مسیرهای بررسی سلامت (/ و /health)
│   └── inference.py                # مسیرهای /v1/models، /generate، /v1/completions، /v1/chat/completions
├── services/
│   ├── __init__.py
│   └── vllm_service.py             # رپر AsyncLLMEngine و AutoTokenizer
├── app.py                          # کارخانه ساخت اپلیکیشن FastAPI (create_app)
├── config.py                       # تنظیمات محیطی با Pydantic (Settings)
├── main.py                         # نقطه ورود اجرای محلی Ray Serve
├── pyproject.toml                  # متادیتا، محدودیت نسخه‌ها و overrideهای PyTorch CPU
├── uv.lock                         # قفل دقیق تمام وابستگی‌ها
├── Dockerfile                      # تصویر کانتینر چندمرحله‌ای برای vLLM CPU
├── docker-bake.hcl                 # پیکربندی بیلد Docker Buildx Bake
├── .dockerignore                   # فیلتر فایل‌های کانتکس بیلد Docker
├── ai-usage.md                     # گزارش تغییرات انجام‌شده با کمک هوش مصنوعی
└── README.md                       # مستند جامع پروژه
```

---

## معماری سیستم

سیستم با الگوی **معماری لایه‌ای ماژولار (Modular Layered Architecture)** و **تزریق وابستگی (Dependency Injection)** طراحی شده تا چرخه حیات موتور استنتاج (`vLLM`)، لایه وب (`FastAPI`) و زمان اجرای توزیع‌شده (`Ray Serve`) به‌طور کامل از هم تفکیک شوند.

### نمودار اجزا و لایه‌ها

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

### مسئولیت لایه‌ها و اجزا

1. **نقطه ورود و استقرار ([main.py](main.py) و [deployments/qwen_deployment.py](deployments/qwen_deployment.py)):**
   - `main.py` تنظیمات را از `get_settings()` می‌خواند، سرور HTTP سرویس Ray Serve را روی `settings.host` و `settings.port` راه‌اندازی (`serve.start`) و سپس `entrypoint` را با `serve.run(entrypoint, blocking=True)` اجرا می‌کند.
   - `QwenVLLMDeployment` با دکوراتور `@serve.deployment` پیکربندی منابع (`name`، `num_replicas`، `num_cpus`، `num_gpus`) را از `_settings = get_settings()` دریافت کرده و از `ray.serve._private.http_util.ASGIAppReplicaWrapper` ارث‌بری می‌کند (`__fastapi_docs_path__ = "/docs"`).
   - در `__init__` روی هر Replica، ابتدا `VLLMService(settings)` ساخته می‌شود، سپس `create_app(settings=settings, vllm_service=self.vllm_service)` نمونه FastAPI را می‌سازد و با `super().__init__(app)` به Ray Serve تحویل می‌دهد.
   - `entrypoint = QwenVLLMDeployment.bind()` گراف بایندشده برای اجرا از طریق `serve run main:entrypoint` یا `RayService` است.

2. **کارخانه اپلیکیشن ([app.py](app.py)):**
   - تابع `create_app(settings=None, vllm_service=None)` نمونه `FastAPI` را با مسیرهای `/docs`، `/redoc` و `/openapi.json` می‌سازد، `settings` و `vllm_service` را در `app.state` قرار می‌دهد و روترهای `health_router` و `inference_router` را متصل می‌کند.

3. **تنظیمات ([config.py](config.py)):**
   - کلاس `Settings(BaseModel)` با متد `from_env()` تمام تنظیمات برنامه، موتور vLLM و Ray Serve را از متغیرهای محیطی می‌خواند و با `@lru_cache` در `get_settings()` کش می‌شود. مقادیر عددی با `Field(ge=..., le=..., gt=...)` اعتبارسنجی می‌شوند.

4. **مسیریابی و تزریق وابستگی ([routes/](routes/__init__.py)):**
   - [routes/dependencies.py](routes/dependencies.py): تابع `get_app_settings` تنظیمات را از `request.app.state.settings` (یا `get_settings()`) می‌خواند و `get_vllm_service` سرویس `vllm_service` را از `request.app.state` برمی‌گرداند؛ در صورت مقداردهی‌نشدن موتور، خطای `HTTP 503 Service Unavailable` با پیام `"Inference engine is not initialized"` صادر می‌شود.
   - [routes/health.py](routes/health.py): مسیرهای `GET /` و `GET /health` برای بررسی سلامت و مدل فعال.
   - [routes/inference.py](routes/inference.py): مسیرهای `GET /v1/models`، `POST /generate`، `POST /v1/completions` و `POST /v1/chat/completions`.

5. **اسکیماهای داده ([models/](models/__init__.py)):**
   - درخواست‌ها: `GenerateRequest`، `CompletionRequest` (با ولیدیتور `validate_prompt_not_empty` برای رد کردن لیست خالی) و `ChatCompletionRequest` / `ChatMessage`.
   - پاسخ‌ها ([models/responses.py](models/responses.py)): `HealthResponse`، `ModelCard`، `ModelListResponse`، `GenerateResponse`، `UsageInfo`، `CompletionChoice`، `CompletionResponse`، `ChatResponseMessage`، `ChatCompletionChoice` و `ChatCompletionResponse`.

6. **لایه سرویس استنتاج ([services/vllm_service.py](services/vllm_service.py)):**
   - `VLLMService` در `__init__` توکنایزر (`AutoTokenizer.from_pretrained`) و موتور غیرهمگام (`AsyncLLMEngine.from_engine_args`) را بارگذاری می‌کند.
   - `_run_vllm` برای هر درخواست یک `uuid.uuid4()` تولید کرده، جریان خروجی `self.engine.generate(...)` را تا رسیدن آخرین `RequestOutput` مصرف می‌کند و در صورت نبود خروجی `RuntimeError` پرتاب می‌کند.
   - `_build_usage` تعداد توکن‌های پرامپت و پاسخ را محاسبه می‌کند و `chat_complete` پیام‌ها را با `tokenizer.apply_chat_template(..., tokenize=False, add_generation_prompt=True)` به پرامپت مدل تبدیل می‌کند.

### چرخه راه‌اندازی و پردازش درخواست

```mermaid
sequenceDiagram
    participant C as کلاینت
    participant Ray as Ray Serve Replica
    participant D as dependencies.py
    participant S as VLLMService
    participant T as AutoTokenizer
    participant E as AsyncLLMEngine

    Note over Ray,E: زمان راه‌اندازی Replica (__init__)
    Ray->>S: VLLMService(settings)
    S->>T: AutoTokenizer.from_pretrained(model_id)
    S->>E: AsyncLLMEngine.from_engine_args(...)
    Ray->>Ray: app = create_app(settings, vllm_service)
    Ray->>Ray: super().__init__(app)

    Note over C,E: زمان اجرای درخواست POST /v1/chat/completions
    C->>Ray: POST /v1/chat/completions (JSON)
    Ray->>D: Depends(get_vllm_service)
    D-->>Ray: app.state.vllm_service
    Ray->>S: await chat_complete(payload)
    S->>T: apply_chat_template(messages, add_generation_prompt=True)
    T-->>S: formatted_prompt
    S->>E: engine.generate(formatted_prompt, SamplingParams, request_id)
    E-->>S: RequestOutput (final)
    S-->>Ray: ChatCompletionResponse + UsageInfo
    Ray-->>C: HTTP 200 OK
```

### معماری کانتینر ([Dockerfile](Dockerfile))

تصویر کانتینر با الگوی **Multi-stage Build** روی پایه `rayproject/ray:2.44.1-py311-cpu` ساخته می‌شود:
- **مرحله `deps`:** کپی باینری `uv` از `ghcr.io/astral-sh/uv:0.7.9`، مانت‌کردن `pyproject.toml` و `uv.lock` با `--mount=type=bind`، و نصب پکیج‌ها در `/opt/venv` از طریق `uv sync --frozen --no-dev --no-install-project` با کش `/root/.cache/uv`.
- **مرحله `runtime`:** نصب `libnuma1` (نیازمندی کرنل CPU در vLLM)، `vim` و `tini`؛ کپی `/opt/venv` و سورس پروژه به `/app` با مالکیت `1000:100` (`ray:users`)؛ تنظیم متغیرهای محیطی CPU برای vLLM؛ اجرا با کاربر غیرروت `USER ray`؛ اکسپوز پورت‌های `8000`، `6379`، `8265` و `10001`؛ و نقطه ورود `ENTRYPOINT ["tini", "--", "python", "main.py"]`.

---

## روند پیاده‌سازی و تکامل پروژه

مسیر پیاده‌سازی پروژه بر اساس تاریخچه واقعی مخزن Git و [ai-usage.md](ai-usage.md) در ۵ فاز متوالی انجام شده است:

```mermaid
flowchart LR
    P1["فاز ۱: راه‌اندازی پایه<br/>(a1d4e42, e23ef42)"]
    P2["فاز ۲: ماژولارسازی<br/>(6f19ede)"]
    P3["فاز ۳: کانتینرسازی CPU<br/>(5156ae0)"]
    P4["فاز ۴: Docker Bake و CI/CD<br/>(5df8d6f .. e4e76f7)"]
    P5["فاز ۵: پایدارسازی نسخه 0.1.2<br/>(b6d3a07 .. b871b61)"]

    P1 --> P2 --> P3 --> P4 --> P5
```

1. **فاز ۱ — راه‌اندازی اولیه مخزن (`a1d4e42`، `e23ef42`):**
   ایجاد `.gitignore` پایتون، تعریف قانون ثبت تغییرات هوش مصنوعی (`.agents/rules/ai-usage.md` و `ai-usage.md`) و ایجاد اسکلت اولیه `pyproject.toml`، `.python-version` (`3.11`) و `main.py`.
2. **فاز ۲ — بازآفرینی از اسکریپت یکپارچه به معماری لایه‌ای (`6f19ede`):**
   حذف اسکریپت تک‌فایلی `qwen.py` و تفکیک آن به لایه‌های `config.py`، `models/`، `services/vllm_service.py`، `routes/`، `app.py` و `deployments/qwen_deployment.py` همراه با مستندات OpenAPI و تولید `uv.lock`.
3. **فاز ۳ — کانتینرسازی برای محیط CPU (`5156ae0`):**
   افزودن `Dockerfile` و `.dockerignore` بر پایه `rayproject/ray:2.44.1-py311-cpu`، نصب ویل CPU برای `vllm`، تنظیم `override-dependencies` برای `torch` از ایندکس `pytorch-cpu`، و جایگزینی نیاز به `initContainers` در استقرار Kubernetes `RayService`.
4. **فاز ۴ — اتوماسیون بیلد و انتشار (`5df8d6f`، `4ce1643`، `e4e76f7`):**
   ایجاد [docker-bake.hcl](docker-bake.hcl) برای هدف `linux/amd64` و ایجاد پایپ‌لاین [`.github/workflows/docker-publish.yml`](.github/workflows/docker-publish.yml) جهت ساخت و انتشار خودکار تصویر در `ghcr.io` روی شاخه `main`.
5. **فاز ۵ — رفع خطاهای زمان اجرا و تزریق وابستگی در نسخه `0.1.2` (`b6d3a07`، `318f754`، `ba5bef0`، `b871b61`):**
   - هم‌ترازی `torchvision==0.25.0+cpu` و `torchaudio==2.10.0+cpu` با `torch==2.10.0+cpu` در `pyproject.toml` و `uv.lock` برای رفع `RuntimeError: operator torchvision::nms does not exist`.
   - محدودکردن نسخه FastAPI به `>=0.115.0,<0.142.0` (`0.141.1`) برای جلوگیری از خطای `_thread.lock` ناشی از `NativeTelemetry`.
   - جایگزینی `@serve.ingress(fastapi_app)` با `ASGIAppReplicaWrapper` و ساخت `FastAPI` در `__init__` روی Replica (حذف خطای سریال‌سازی `cloudpickle` و حذف کد fallback از `routes/dependencies.py`).
   - به‌روزرسانی `Dockerfile` به تزریق مستقیم باینری `uv:0.7.9`، استفاده از bind mount و `uv sync --frozen --no-dev --no-install-project`، بازگرداندن `EXPOSE 8000 6379 8265 10001`، و ارتقای نسخه به `0.1.2`.

---

## تصمیمات فنی (ADRs)

### ADR-01: استفاده از `ASGIAppReplicaWrapper` به‌جای `@serve.ingress`
- **مسئله:** در حالت `@serve.ingress(fastapi_app)`، نمونه `FastAPI` و روترهای آن در زمان import ساخته می‌شدند و Ray Serve هنگام ارسال کلاس به Actorها مجبور به سریال‌سازی آن‌ها با `cloudpickle` بود که به‌دلیل وجود `_thread.lock` در ساختار داخلی `APIRouter` شکست می‌خورد. همچنین تزریق `self.vllm_service` به `app.state` نیازمند lookup از `serve.get_replica_context()` بود.
- **تصمیم:** ارث‌بری `QwenVLLMDeployment` از `ray.serve._private.http_util.ASGIAppReplicaWrapper` و اجرای `create_app(settings=settings, vllm_service=self.vllm_service)` درون `__init__` روی Replica.
- **پیامد:** حذف کامل سریال‌سازی `FastAPI` با `cloudpickle` و تزریق مستقیم و تمیز `app.state.vllm_service`. نکته قابل توجه این است که `ASGIAppReplicaWrapper` در ماژول `_private` رِی سرو قرار دارد و هنگام ارتقای `ray[serve]` به نسخه‌های بالاتر از `2.44.1` باید سازگاری آن بررسی شود.

### ADR-02: محدودکردن نسخه FastAPI به `<0.142.0`
- **مسئله:** از نسخه `0.142.0` به بعد، FastAPI از `NativeTelemetry` استفاده می‌کند که شامل `_thread.lock` است و در تعامل با Ray Serve باعث خطای پیکلینگ می‌شود.
- **تصمیم:** قید `fastapi>=0.115.0,<0.142.0` در `pyproject.toml` و قفل نسخه روی `0.141.1`.

### ADR-03: Override کردن وابستگی‌های PyTorch CPU و نصب ویل مستقیم vLLM CPU
- **مسئله:** نصب پیش‌فرض `vllm` به CUDA وابسته است و عدم هم‌خوانی نسخه `torchvision`/`torchaudio` با `torch==2.10.0+cpu` منجر به خطای زمان اجرای `operator torchvision::nms does not exist` می‌شود.
- **تصمیم:** تعریف `environments = ["sys_platform == 'linux' and platform_machine == 'x86_64'"]`، دریافت مستقیم ویل CPU نسخه `0.17.1+cpu` از GitHub Releases، و قفل `torch==2.10.0+cpu`، `torchvision==0.25.0+cpu` و `torchaudio==2.10.0+cpu` در `[tool.uv] override-dependencies` از ایندکس صریح `pytorch-cpu`.
- **پیامد:** بیلد تکرارپذیر و بدون پکیج‌های حجیم CUDA؛ اجرای بومی پروژه تنها روی لینوکس `x86_64` پشتیبانی می‌شود و در ویندوز/مک باید از Docker استفاده کرد.

### ADR-04: الگوی App Factory و تزریق وابستگی از طریق `app.state`
- **تصمیم:** جداسازی ساخت اپلیکیشن در `create_app` و دسترسی به سرویس استنتاج از طریق `Depends(get_vllm_service)`.
- **مزایا:** قابلیت تست‌پذیری بالا با جایگزینی `app.state.vllm_service` در تست‌ها و بازگرداندن صریح وضعیت `503 Service Unavailable` در صورت آماده‌نبودن موتور.

### ADR-05: استفاده از `AsyncLLMEngine` و `apply_chat_template` در `VLLMService`
- **تصمیم:** استفاده از `AsyncLLMEngine` برای عدم مسدودسازی Event Loop و `AutoTokenizer.apply_chat_template` برای قالب‌بندی استاندارد مکالمه.
- **محدودیت‌های فعلی پیاده‌سازی:**
  1. خروجی `engine.generate` در `_run_vllm` تا آخرین خروجی تجمیع شده و پاسخ به‌صورت یکجا (non-streaming) برگردانده می‌شود.
  2. در `/v1/completions`، با وجود پذیرش `Union[str, List[str]]` در `CompletionRequest.prompt`، در `VLLMService.complete` فعلاً تنها اولین عضو لیست (`req.prompt[0]`) پردازش می‌شود.
  3. سقف `max_new_tokens` در `/generate` برابر `64` و سقف `max_tokens` در `/v1/completions` و `/v1/chat/completions` برابر `512` تعیین شده تا مصرف CPU و حافظه کنترل شود.

### ADR-06: مدیریت تنظیمات دو مرحله‌ای در Ray Serve
- **تصمیم:** خواندن `_settings = get_settings()` در سطح ماژول [deployments/qwen_deployment.py](deployments/qwen_deployment.py) برای مقداردهی پارامترهای دکوراتور `@serve.deployment`، و خواندن مجدد `get_settings()` در `__init__` روی Replica و `default_factory` مدل‌ها.

### ADR-07: طراحی بهینه `Dockerfile` برای vLLM CPU
- **تصمیم:** هم‌سان‌سازی ایمیج پایه `deps` و `runtime` (`rayproject/ray:2.44.1-py311-cpu`)، استفاده از `uv:0.7.9` با bind mount برای کش بهینه لایه وابستگی‌ها، نصب `libnuma1` و `tini`، اجرای غیرروت (`USER ray`)، و تنظیم `TORCH_COMPILE_DISABLE=1`، `VLLM_TARGET_DEVICE=cpu`، `VLLM_CPU_KVCACHE_SPACE=2` و `VLLM_CPU_OMP_THREADS_BIND=nobind` برای پایداری در کانتینرها و cgroups.

### ADR-08: یکپارچه‌سازی Docker Bake و GitHub Actions
- **تصمیم:** استفاده از [docker-bake.hcl](docker-bake.hcl) و `docker/bake-action@v6` در [docker-publish.yml](.github/workflows/docker-publish.yml) با استخراج خودکار نسخه از `pyproject.toml` (`uv version --short`) و کش لایه‌ای `type=gha,mode=max`.

---

## پیکربندی و متغیرهای محیطی

تمام تنظیمات در [config.py](config.py) تعریف شده‌اند و با متغیرهای محیطی قابل بازنویسی هستند:

| متغیر | مقدار پیش‌فرض | توضیح |
| --- | --- | --- |
| `APP_TITLE` | `Qwen Serve API` | عنوان اپلیکیشن در OpenAPI |
| `APP_VERSION` | `0.1.2` | نسخه اپلیکیشن در OpenAPI |
| `MODEL_ID` | `Qwen/Qwen2.5-0.5B-Instruct` | شناسه مدل HuggingFace |
| `MODEL_OWNED_BY` | `qwen` | مالک مدل در پاسخ `/v1/models` |
| `VLLM_DTYPE` | `bfloat16` | نوع داده وزن‌های مدل در vLLM |
| `VLLM_ENFORCE_EAGER` | `true` | اجرای eager (فعال با `1/true/yes/on`) |
| `VLLM_MAX_MODEL_LEN` | `2048` | حداکثر طول کانتکست (`>= 1`) |
| `DEPLOYMENT_NAME` | `qwen_vllm_deployment` | نام Deployment در Ray Serve |
| `RAY_NUM_REPLICAS` | `1` | تعداد Replicaهای Ray Serve (`>= 1`) |
| `RAY_NUM_CPUS` | `4` | تعداد CPU هر Replica (`> 0`) |
| `RAY_NUM_GPUS` | `0` | تعداد GPU هر Replica (`>= 0`) |
| `SERVE_HOST` | `0.0.0.0` | آدرس شنود HTTP در `main.py` |
| `SERVE_PORT` | `8000` | پورت HTTP در `main.py` (`1..65535`) |

---

## مرجع API

مستندات تعاملی پس از اجرا در مسیرهای زیر در دسترس هستند:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

| متد و مسیر | توضیح | ورودی کلیدی و محدودیت‌ها | خروجی |
| --- | --- | --- | --- |
| `GET /` و `GET /health` | بررسی سلامت سرویس | — | `{"status": "ok", "model": "..."}` |
| `GET /v1/models` | فهرست مدل‌های فعال (OpenAI) | — | `ModelListResponse` |
| `POST /generate` | تولید متن ساده | `prompt`، `max_new_tokens` (`1..64`، پیش‌فرض `64`)، `temperature` (`0..2`، پیش‌فرض `0.7`) | `{"text": "..."}` |
| `POST /v1/completions` | تکمیل متن (OpenAI) | `model`، `prompt` (`str` یا لیست غیرخالی)، `max_tokens` (`1..512`)، `temperature` (`0..2`)، `top_p` (`(0, 1]`) | `CompletionResponse` (`cmpl-...`) |
| `POST /v1/chat/completions` | تکمیل چت با قالب مدل (OpenAI) | `model`، `messages` (حداقل ۱ پیام با `role` غیرخالی و `content`)، `max_tokens` (`1..512`)، `temperature` (`0..2`)، `top_p` (`(0, 1]`) | `ChatCompletionResponse` (`chatcmpl-...`) |

نمونه درخواست Chat Completion:

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-0.5B-Instruct",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ],
    "max_tokens": 128,
    "temperature": 0.7
  }'
```

---

## اجرا، کانتینر و استقرار

### اجرای محلی (فقط Linux `x86_64`)

```bash
uv sync
uv run serve run main:entrypoint
# یا
uv run python main.py
```

### بیلد و اجرای Docker

```bash
# بیلد با Docker
docker build -t serve-api:latest .

# یا بیلد با Docker Bake (پلتفرم linux/amd64)
APP_VERSION=0.1.2 docker buildx bake

# اجرای کانتینر
docker run --rm -p 8000:8000 -p 8265:8265 serve-api:latest
```

### استقرار در Kubernetes (`RayService`)

در استفاده از این ایمیج درون کلاستر Kubernetes با KubeRay (`RayService`):
- نیازی به `initContainers` برای نصب پکیج‌ها یا مانت سورس با `ConfigMap` نیست؛ تصویر آماده به `ray-head` (و workerها) داده می‌شود.
- در `serveConfigV2` مقدار `import_path: main:entrypoint` تنظیم شود.
- منابع پاد باید متناسب با `RAY_NUM_CPUS` (پیش‌فرض `4`)، `VLLM_CPU_KVCACHE_SPACE` (پیش‌فرض `2` گیگابایت) و حافظه وزن‌های مدل در نظر گرفته شوند.

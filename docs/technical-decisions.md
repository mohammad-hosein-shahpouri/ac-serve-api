# تصمیمات فنی و معماری (Technical Decisions / ADRs)

این سند تصمیمات کلیدی فنی اتخاذشده در طراحی و پیاده‌سازی پروژه **Serve API** را همراه با دلیل انتخاب، گزینه‌های جایگزین و پیامدهای هر تصمیم مستند می‌کند.

---

## فهرست تصمیمات

- [ADR-01: استفاده از `ASGIAppReplicaWrapper` به‌جای `@serve.ingress`](#adr-01-استفاده-از-asgiappreplicawrapper-بهجای-serveingress)
- [ADR-02: محدودکردن نسخه FastAPI به `<0.142.0`](#adr-02-محدودکردن-نسخه-fastapi-به-01420)
- [ADR-03: قفل‌کردن و Override کردن وابستگی‌های CPU برای PyTorch و vLLM](#adr-03-قفلکردن-و-override-کردن-وابستگیهای-cpu-برای-pytorch-و-vllm)
- [ADR-04: الگوی App Factory و تزریق وابستگی از طریق `app.state`](#adr-04-الگوی-app-factory-و-تزریق-وابستگی-از-طریق-appstate)
- [ADR-05: استفاده از `AsyncLLMEngine` و قالب چت HuggingFace در `VLLMService`](#adr-05-استفاده-از-asyncllmengine-و-قالب-چت-huggingface-در-vllmservice)
- [ADR-06: مدیریت تنظیمات با Pydantic و الگوی خواندن دوگانه در Ray Serve](#adr-06-مدیریت-تنظیمات-با-pydantic-و-الگوی-خواندن-دوگانه-در-ray-serve)
- [ADR-07: طراحی چندمرحله‌ای `Dockerfile` با `uv` و متغیرهای بهینه‌سازی vLLM CPU](#adr-07-طراحی-چندمرحلهای-dockerfile-با-uv-و-متغیرهای-بهینهسازی-vllm-cpu)
- [ADR-08: استفاده از Docker Bake و GitHub Actions با کش GHA](#adr-08-استفاده-از-docker-bake-و-github-actions-با-کش-gha)

---

## ADR-01: استفاده از `ASGIAppReplicaWrapper` به‌جای `@serve.ingress`

- **وضعیت:** پذیرفته‌شده (نسخه `0.1.2`)
- **زمینه:** در پیاده‌سازی اولیه (`deployments/qwen_deployment.py`)، نمونه `fastapi_app` در سطح ماژول ساخته و با دکوراتور `@serve.ingress(fastapi_app)` به کلاس `QwenVLLMDeployment` متصل شده بود.
- **مسئله:**
  1. Ray Serve برای ارسال تعریف Deployment به Actorهای کارگر، کلاس و اشیای متصل‌شده در دکوراتور را با `cloudpickle` سریال‌سازی می‌کند. اجزای داخلی `APIRouter` یا برخی ساختارهای FastAPI شامل `_thread.lock` هستند که قابل پیکل‌شدن نیستند و هنگام راه‌اندازی شکست می‌خورند.
  2. وقتی `fastapi_app` قبل از ساخت Replica ایجاد می‌شد، تزریق `self.vllm_service` به `fastapi_app.state` شکننده بود و نیاز به کد fallback در `routes/dependencies.py` برای خواندن مستقیم از `serve.get_replica_context().servable_object` داشت.
- **تصمیم:** کلاس `QwenVLLMDeployment` مستقیماً از `ray.serve._private.http_util.ASGIAppReplicaWrapper` ارث‌بری می‌کند و `create_app(settings=settings, vllm_service=self.vllm_service)` درون `__init__` (یعنی پس از ساخت Actor و در فرآیند Replica) صدا زده می‌شود.
- **مزایا:**
  - حذف کامل نیاز به سریال‌سازی شیء `FastAPI` توسط `cloudpickle`.
  - تزریق تمیز و قطعی `settings` و `vllm_service` در `app.state` هم‌زمان با ساخت Replica.
  - حذف منطق پیچیده `serve.get_replica_context()` از `routes/dependencies.py`.
- **محدودیت / ریسک:** `ASGIAppReplicaWrapper` در ماژول `_private` کتابخانه Ray Serve قرار دارد؛ بنابراین هنگام ارتقای نسخه `ray[serve]` (فراتر از `2.44.1`) باید سازگاری آن بررسی شود. همچنین ویژگی `__fastapi_docs_path__ = "/docs"` به‌صورت صریح روی کلاس تعریف شده تا رفتار مستندات در Ray Serve حفظ شود.

---

## ADR-02: محدودکردن نسخه FastAPI به `<0.142.0`

- **وضعیت:** پذیرفته‌شده
- **زمینه:** در `pyproject.toml` محدودیت `fastapi>=0.115.0,<0.142.0` اعمال و در `uv.lock` نسخه `0.141.1` قفل شده است.
- **مسئله:** نسخه‌های `0.142+` از FastAPI دارای مکانیزم `NativeTelemetry` هستند که اشیای `_thread.lock` را در لایه‌های داخلی اپلیکیشن ایجاد می‌کنند و در تعامل با Ray Serve / `cloudpickle` باعث خطای زمان راه‌اندازی می‌شوند.
- **تصمیم:** نگه‌داشتن نسخه FastAPI زیر `0.142.0`.
- **پیامدها:** پایداری کامل در کنار Ray `2.44.1`؛ در آینده برای ارتقا به FastAPI جدیدتر باید هم‌زمان با تست یکپارچه Ray Serve انجام شود.

---

## ADR-03: قفل‌کردن و Override کردن وابستگی‌های CPU برای PyTorch و vLLM

- **وضعیت:** پذیرفته‌شده
- **زمینه:** هدف پروژه اجرای vLLM روی نودهای CPU (بدون GPU) در محیط `linux/x86_64` است.
- **مسئله:**
  - پکیج `vllm` روی PyPI به‌طور پیش‌فرض به نسخه‌های CUDA متکی است.
  - ویل رسمی CPU vLLM (`v0.17.1+cpu`) به `torch==2.10.0+cpu` نیاز دارد، اما اگر `torchvision` یا `torchaudio` از مخزن عمومی PyPI (نسخه CUDA یا ناسازگار) حل شوند، در زمان اجرا خطای باینری زیر رخ می‌دهد:
    `RuntimeError: operator torchvision::nms does not exist`
- **تصمیم (در `pyproject.toml`):**
  1. محدودکردن محیط هدف `uv` به `sys_platform == 'linux' and platform_machine == 'x86_64'`.
  2. استفاده از ویل صریح GitHub Releases برای `vllm`:
     `vllm-0.17.1+cpu-cp38-abi3-manylinux_2_35_x86_64.whl`
  3. تعریف ایندکس صریح `pytorch-cpu` (`https://download.pytorch.org/whl/cpu`) و قفل‌کردن هر سه پکیج در `[tool.uv] override-dependencies`:
     - `torch==2.10.0+cpu`
     - `torchvision==0.25.0+cpu`
     - `torchaudio==2.10.0+cpu`
- **پیامدها:** محیط اجرا کاملاً تکرارپذیر است و از دانلود پکیج‌های حجیم CUDA در تصویر Docker جلوگیری می‌شود. با این حال، توسعه و اجرای مستقیم `vllm` تنها روی لینوکس `x86_64` امکان‌پذیر است (در سیستم‌عامل‌های دیگر مثل Windows یا macOS باید از Docker استفاده شود).

---

## ADR-04: الگوی App Factory و تزریق وابستگی از طریق `app.state`

- **وضعیت:** پذیرفته‌شده
- **تصمیم:** به‌جای ایجاد یک نمونه سراسری از `FastAPI` و `VLLMService` در سطح ماژول، تابع `create_app(settings, vllm_service)` پیاده‌سازی شده و وابستگی‌ها از طریق `request.app.state` و توابع `Depends(...)` در `routes/dependencies.py` تزریق می‌شوند.
- **مزایا:**
  - امکان نوشتن تست‌های واحد برای مسیرها با جایگزین‌کردن `app.state.vllm_service` (Mocking) بدون نیاز به بارگذاری واقعی مدل سنگین.
  - مدیریت صریح خطای عدم آماده‌بودن موتور استنتاج با بازگرداندن کد استاندارد `503 Service Unavailable`.

---

## ADR-05: استفاده از `AsyncLLMEngine` و قالب چت HuggingFace در `VLLMService`

- **وضعیت:** پذیرفته‌شده
- **تصمیم:**
  - استفاده از `vllm.AsyncLLMEngine` برای پردازش غیرهمگام درخواست‌ها در رویدادحلقه (`asyncio`) سرور ASGI.
  - استفاده از `AutoTokenizer.apply_chat_template(..., tokenize=False, add_generation_prompt=True)` برای تبدیل آرایه پیام‌های OpenAI به فرمت مورد انتظار مدل (به‌طور پیش‌فرض `Qwen2.5-0.5B-Instruct`).
- **جزئیات پیاده‌سازی و محدودیت‌های شناخته‌شده فعلی:**
  1. **عدم ارسال استریم به کلاینت (Non-streaming HTTP):** در متد `_run_vllm` خروجی‌های `self.engine.generate` در حلقه `async for` مصرف می‌شوند و تنها آخرین `RequestOutput` پس از اتمام تولید به کلاینت برگردانده می‌شود (فیلد `stream` در اسکیمای درخواست‌ها وجود ندارد).
  2. **رفتار لیست پرامپت در `/v1/completions`:** گرچه `CompletionRequest.prompt` نوع `Union[str, List[str]]` را می‌پذیرد، در `VLLMService.complete` فعلاً تنها اولین آیتم لیست (`req.prompt[0]`) پردازش می‌شود.
  3. **سقف توکن در اسکیماها:** در `GenerateRequest` سقف `max_new_tokens` روی `64` (`le=64`) و در `CompletionRequest` و `ChatCompletionRequest` سقف `max_tokens` روی `512` (`le=512`) محدود شده تا مصرف CPU و حافظه در استنتاج CPU کنترل شود.

---

## ADR-06: مدیریت تنظیمات با Pydantic و الگوی خواندن دوگانه در Ray Serve

- **وضعیت:** پذیرفته‌شده
- **تصمیم:** کلاس `Settings` در `config.py` تمام پیکربندی را با اعتبارسنجی عددی نگه می‌دارد و `get_settings()` با `@lru_cache` کش می‌شود.
- **نکته معماری مهم:** در `deployments/qwen_deployment.py`:
  - تنظیمات یک‌بار در سطح ماژول (`_settings = get_settings()`) خوانده می‌شود تا پارامترهای دکوراتور `@serve.deployment` (`name`، `num_replicas`، `num_cpus`، `num_gpus`) در زمان ایمپورت ماژول مقداردهی شوند.
  - یک‌بار دیگر داخل `QwenVLLMDeployment.__init__` فراخوانی می‌شود تا تنظیمات در فرآیند Replica (در صورت اجرا روی کلاستر توزیع‌شده و تنظیم متغیرهای محیطی روی Worker) خوانده شوند.
  - همچنین توجه شود در مدل‌های `CompletionRequest` و `ChatCompletionRequest` مقدار پیش‌فرض فیلد `model` از طریق `default_factory=lambda: get_settings().model_id` گرفته می‌شود تا نام مدل با `MODEL_ID` محیطی همگام باشد.

---

## ADR-07: طراحی چندمرحله‌ای `Dockerfile` با `uv` و متغیرهای بهینه‌سازی vLLM CPU

- **وضعیت:** پذیرفته‌شده
- **تصمیمات ساختاری در `Dockerfile`:**
  1. **تصویر پایه یکسان در هر دو مرحله (`rayproject/ray:2.44.1-py311-cpu`):** تضمین سازگاری ABI پایتون `3.11` و نسخه‌های سیستم‌عاملی Ray بین مرحله بیلد و اجرا.
  2. **تزریق باینری `uv:0.7.9` و Bind Mount:** کپی مستقیم `uv` از تصویر رسمی `ghcr.io/astral-sh/uv:0.7.9` و مانت کردن `pyproject.toml` و `uv.lock` به‌جای `COPY` باعث می‌شود کش لایه نصب وابستگی‌ها فقط هنگام تغییر فایل‌های قفل باطل شود و تصویر نهایی شامل کش‌های اضافی نباشد.
  3. **اجرای `uv sync --frozen --no-dev --no-install-project`:** نصب قطعی دقیقاً مطابق `uv.lock` بدون نصب پکیج پروژه به‌صورت editable در `/opt/venv`.
  4. **نصب `libnuma1` و `tini`:** `libnuma1` پیش‌نیاز کتابخانه‌های CPU در vLLM است و `tini` به‌عنوان PID 1 مدیریت سیگنال (`SIGTERM`/`SIGINT`) و پاک‌سازی فرآیندهای فرزند Ray را بر عهده دارد.
  5. **کاربر غیرروت (`USER ray` با UID `1000` و GID `100`):** کاهش سطح دسترسی امنیتی کانتینر.
  6. **تنظیمات پیش‌فرض vLLM CPU:**
     - `TORCH_COMPILE_DISABLE="1"`: جلوگیری از سربار و خطاهای احتمالی کامپایل گراف PyTorch روی CPU.
     - `VLLM_TARGET_DEVICE="cpu"`: فعال‌سازی صریح backend پردازنده مرکزی.
     - `VLLM_CPU_KVCACHE_SPACE="2"`: تخصیص ۲ گیگابایت فضا برای KV Cache روی RAM.
     - `VLLM_CPU_OMP_THREADS_BIND="nobind"`: جلوگیری از خطا یا تداخل Thread Pinning در محیط‌های کانتینری محدودشده با cgroups / Kubernetes.

---

## ADR-08: استفاده از Docker Bake و GitHub Actions با کش GHA

- **وضعیت:** پذیرفته‌شده
- **تصمیم:** استفاده از `docker-bake.hcl` و اکشن `docker/bake-action@v6` در `.github/workflows/docker-publish.yml`.
- **دلایل:**
  - تعریف یکپارچه پلتفرم هدف (`linux/amd64`) و الگوی تگ‌گذاری (`v${APP_VERSION}` و `latest`) برای استفاده در محیط محلی و CI.
  - استخراج نسخه به شکل خودکار با `uv version --short` به‌جای تکرار دستی شماره نسخه در فایل workflow (Single Source of Truth در `pyproject.toml`).
  - بهره‌گیری از کش لایه‌های BuildKit در GitHub Actions (`type=gha,mode=max`) برای کاهش زمان بیلد ویل‌های پایتون و کتابخانه‌های علمی.

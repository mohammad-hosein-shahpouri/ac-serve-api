# روند پیاده‌سازی و تکامل پروژه (Implementation Process)

این سند مسیر واقعی شکل‌گیری، بازآفرینی، کانتینرسازی، اتوماسیون و عیب‌یابی پروژه **Serve API** را بر اساس تاریخچه مخزن Git و گزارش تغییرات (`ai-usage.md`) شرح می‌دهد.

---

## ۱. نمای کلی مراحل توسعه

پروژه در پنج فاز متوالی از یک مخزن خالی به یک سرویس کانتینری آماده استقرار با نسخه `0.1.2` تبدیل شده است:

```mermaid
flowchart LR
    P1["فاز ۱: راه‌اندازی پایه<br/>(.gitignore, pyproject, main.py)"]
    P2["فاز ۲: ماژولارسازی<br/>(FastAPI + Ray Serve + vLLM)"]
    P3["فاز ۳: کانتینرسازی CPU<br/>(Multi-stage Dockerfile)"]
    P4["فاز ۴: اتوماسیون بیلد<br/>(Docker Bake + GitHub Actions)"]
    P5["فاز ۵: پایدارسازی و رفع باگ<br/>(PyTorch CPU + ASGIWrapper + FastAPI pin)"]

    P1 --> P2 --> P3 --> P4 --> P5
```

---

## ۲. شرح گام‌به‌گام فازهای پیاده‌سازی

### فاز ۱: راه‌اندازی اولیه مخزن و قوانین پروژه

- **هدف:** آماده‌سازی ساختار پایه پایتون، الگوی نادیده‌گرفتن فایل‌ها و ثبت مستندات AI.
- **اقدامات انجام‌شده (کامیت‌های `a1d4e42` و `e23ef42`):**
  - ایجاد `.gitignore` استاندارد برای پروژه‌های پایتون و `.agents/rules/ai-usage.md` و `ai-usage.md`.
  - مقداردهی اولیه پروژه با `pyproject.toml`، تعیین نسخه پایتون در `.python-version` (`3.11`) و ایجاد `main.py` و `README.md` اولیه.

### فاز ۲: بازآفرینی از اسکریپت یکپارچه به معماری لایه‌ای

- **هدف:** تبدیل اسکریپت یکپارچه اولیه (`qwen.py`) به یک سرویس ماژولار، تایپ‌شده و سازگار با استاندارد OpenAI.
- **اقدامات انجام‌شده (کامیت `6f19ede`):**
  - حذف `qwen.py` و تفکیک کد به لایه‌های مستقل:
    - **تنظیمات (`config.py`):** استخراج تمام مقادیر سخت‌کدشده به کلاس `Settings` با قابلیت خواندن از متغیرهای محیطی.
    - **مدل‌ها (`models/`):** تعریف اسکیماهای ورودی (`GenerateRequest`، `CompletionRequest`، `ChatCompletionRequest`) و خروجی (`responses.py`) با Pydantic.
    - **سرویس استنتاج (`services/vllm_service.py`):** کپسوله‌سازی `AutoTokenizer` و `AsyncLLMEngine` در کلاس `VLLMService` و محاسبه دقیق `UsageInfo`.
    - **مسیرها (`routes/`):** جداسازی روترهای `health` و `inference` و تعریف توابع تزریق وابستگی در `routes/dependencies.py`.
    - **کارخانه و استقرار (`app.py`، `deployments/qwen_deployment.py`، `main.py`):** ایجاد `create_app` و متصل‌کردن آن به `QwenVLLMDeployment` در Ray Serve.
  - مستندسازی ساختار، متغیرهای محیطی و Endpointها در `README.md` و تولید قفل وابستگی `uv.lock`.

### فاز ۳: کانتینرسازی برای اجرای vLLM روی CPU

- **هدف:** ساخت ایمیج Docker بهینه و آماده برای اجرای روی Kubernetes `RayService` بدون نیاز به نصب وابستگی‌ها در `initContainers`.
- **اقدامات انجام‌شده (کامیت `5156ae0`):**
  - افزودن فایل `Dockerfile` چندمرحله‌ای بر پایه `rayproject/ray:2.44.1-py311-cpu`.
  - تنظیم نصب ویل (wheel) رسمی CPU برای `vllm==0.17.1+cpu` و تنظیم `override-dependencies` برای `torch==2.10.0+cpu` از ایندکس `pytorch-cpu` در `pyproject.toml`.
  - نصب `libnuma1` و `tini` در تصویر runtime و تنظیم متغیرهای محیطی `TORCH_COMPILE_DISABLE`، `VLLM_TARGET_DEVICE`، `VLLM_CPU_KVCACHE_SPACE` و `VLLM_CPU_OMP_THREADS_BIND`.
  - ایجاد `.dockerignore` برای حذف فایل‌های غیرضروری (`.git`، `*.md`، `docs/`، کش‌ها و فایل‌های محیطی) از کانتکس بیلد.

### فاز ۴: خودکارسازی بیلد و انتشار تصویر (Docker Bake + CI/CD)

- **هدف:** استانداردسازی بیلد `linux/amd64` و انتشار خودکار در GitHub Container Registry (`ghcr.io`).
- **اقدامات انجام‌شده (کامیت‌های `5df8d6f`، `4ce1643`، `e4e76f7`):**
  - تعریف فایل `docker-bake.hcl` با متغیرهای `REGISTRY_IMAGE` و `APP_VERSION` و تگ‌های `:v${APP_VERSION}` و `:latest`.
  - ایجاد پایپ‌لاین `.github/workflows/docker-publish.yml` برای اجرا روی پوش به شاخه `main` و `workflow_dispatch`.
  - خواندن خودکار نسخه پروژه از `pyproject.toml` از طریق `uv version --short` و بهره‌گیری از کش GitHub Actions (`type=gha`) برای تسریع بیلدهای بعدی.
  - افزودن `.github/` و `docker-bake.hcl` به `.dockerignore`.

### فاز ۵: عیب‌یابی و رفع مشکلات زمان اجرا در Ray Serve + vLLM (نسخه `0.1.2`)

- **هدف:** رفع خطاهای کشف‌شده هنگام اجرای واقعی سرویس روی کلاستر Ray Serve + vLLM CPU.
- **مشکلات و اصلاحات انجام‌شده (کامیت‌های `b6d3a07`، `318f754`، `ba5bef0`، `b871b61`):**
  1. **ناسازگاری باینری PyTorch / TorchVision:** هم‌تراز کردن `torchvision==0.25.0+cpu` و `torchaudio==2.10.0+cpu` با `torch==2.10.0+cpu` در `[tool.uv] override-dependencies` برای رفع خطای `RuntimeError: operator torchvision::nms does not exist`.
  2. **خطای سریال‌سازی FastAPI 0.142+ در Ray Serve:** محدودکردن نسخه FastAPI به `>=0.115.0,<0.142.0` (قفل‌شده روی `0.141.1`) برای جلوگیری از وجود `_thread.lock` ناشی از `NativeTelemetry`.
  3. **جایگزینی `@serve.ingress` با `ASGIAppReplicaWrapper`:** در نسخه قبلی، `@serve.ingress(fastapi_app)` باعث سریال‌سازی `APIRouter` در زمان بایندشدن می‌شد و خطای `cloudpickle` (`_thread.lock`) یا نیاز به fallback از طریق `serve.get_replica_context()` را ایجاد می‌کرد. با تغییر کلاس `QwenVLLMDeployment` به زیرکلاس `ASGIAppReplicaWrapper` و ساخت `FastAPI` داخل `__init__` روی Replica، هم مشکل سریال‌سازی برطرف شد و هم `vllm_service` به‌طور مستقیم در `app.state` تزریق گردید (و کد fallback از `routes/dependencies.py` حذف شد).
  4. **بهینه‌سازی `Dockerfile`:** کپی مستقیم باینری `uv` از `ghcr.io/astral-sh/uv:0.7.9` (به‌جای `pip install uv`)، استفاده از bind mount برای `pyproject.toml` و `uv.lock` همراه با `uv sync --frozen --no-dev --no-install-project`، و بازگرداندن `EXPOSE 8000 6379 8265 10001`.
  5. **به‌روزرسانی نسخه:** ارتقای نسخه برنامه به `0.1.2` در `pyproject.toml`، `config.py` و `uv.lock`.

---

## ۳. چرخه توسعه و آزمایش محلی

برای توسعه‌دهندگانی که روی این مخزن کار می‌کنند، روند استاندارد توسعه به شکل زیر است:

1. **نصب و همگام‌سازی وابستگی‌ها (محیط لینوکس `x86_64`):**

   ```bash
   uv sync
   ```

2. **اجرای سرویس با Ray Serve CLI (پیشنهادی):**

   ```bash
   uv run serve run main:entrypoint
   ```

   یا اجرای مستقیم اسکریپت پایتون:

   ```bash
   uv run python main.py
   ```

3. **به‌روزرسانی فایل قفل پس از تغییر وابستگی‌ها:**

   ```bash
   uv lock
   ```

4. **بیلد محلی تصویر Docker و تست:**

   ```bash
   docker buildx bake
   # یا
   docker build -t serve-api:latest .
   docker run --rm -p 8000:8000 -p 8265:8265 serve-api:latest
   ```

5. **به‌روزرسانی `ai-usage.md`:** طبق قانون مخزن در `.agents/rules/ai-usage.md`، هرگونه تغییر انجام‌شده با کمک هوش مصنوعی باید در بخش `## Summary of Changes` فایل `ai-usage.md` ثبت شود.

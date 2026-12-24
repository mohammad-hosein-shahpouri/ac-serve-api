# مستندات پروژه Serve API

پروژه **Serve API** یک سرویس استنتاج (Inference API) سازگار با استاندارد OpenAI برای مدل‌های زبانی بزرگ (LLM) است که بر پایه **FastAPI**، **Ray Serve** و **vLLM (نسخه CPU)** پیاده‌سازی شده و به‌صورت پیش‌فرض مدل `Qwen/Qwen2.5-0.5B-Instruct` را سرو می‌کند.

این پوشه مستندات فنی کامل پروژه را شامل معماری سیستم، روند پیاده‌سازی، تصمیمات فنی و مرجع عملیاتی API در بر می‌گیرد.

---

## فهرست مستندات

| سند | موضوع | مخاطب اصلی |
| --- | --- | --- |
| [معماری سیستم (architecture.md)](./architecture.md) | لایه‌های معماری، مسئولیت هر ماژول، نمودارهای جریان داده و چرخه حیات درخواست، و معماری کانتینر | معماران نرم‌افزار، توسعه‌دهندگان |
| [روند پیاده‌سازی (implementation-process.md)](./implementation-process.md) | سیر تکامل پروژه از نقطه شروع تا نسخه `0.1.2` بر اساس تاریخچه مخزن، جریان توسعه و بیلد | توسعه‌دهندگان، تیم فنی |
| [تصمیمات فنی (technical-decisions.md)](./technical-decisions.md) | تصمیمات کلیدی معماری و زیرساختی (ADRها)، چالش‌های زمان اجرا و راهکارهای انتخاب‌شده | معماران، توسعه‌دهندگان ارشد، DevOps |
| [مرجع API، پیکربندی و عملیات (api-and-operations.md)](./api-and-operations.md) | جزئیات کامل Endpointها، اسکیماهای ورودی/خروجی، متغیرهای محیطی و راهنمای استقرار | توسعه‌دهندگان کلاینت، DevOps / SRE |

---

## نمای کلی پشته فناوری (Tech Stack)

| جزء | فناوری / نسخه (قفل‌شده در `uv.lock`) | نقش در سیستم |
| --- | --- | --- |
| زبان و زمان اجرا | Python `3.11` (`>=3.11,<3.12`) روی `linux/x86_64` | بستر اجرای موتور استنتاج و وب‌سرویس |
| مدیریت پکیج و قفل وابستگی | `uv` (نسخه `0.7.9` در تصویر Docker) | مدیریت محیط مجازی، حل وابستگی و بیلد تکرارپذیر (`uv.lock`) |
| لایه وب و OpenAPI | FastAPI `0.141.1` (`>=0.115.0,<0.142.0`) | تعریف مسیرها، مستندات Swagger/ReDoc و تزریق وابستگی |
| اعتبارسنجی داده و تنظیمات | Pydantic `2.14.4` (`>=2.10.0`) | مدل‌های درخواست/پاسخ و نگاشت متغیرهای محیطی |
| فریم‌ورک سروینگ توزیع‌شده | Ray Serve `2.44.1` (`ray[serve]==2.44.1`) | مدیریت Replicaها، تخصیص منابع CPU/GPU و میزبانی ASGI |
| موتور استنتاج LLM | vLLM `0.17.1+cpu` + PyTorch `2.10.0+cpu` | موتور غیرهمگام `AsyncLLMEngine` و KV Cache روی CPU |
| توکنایزر و قالب چت | Transformers `4.57.6` (`>=4.46.0`) | بارگذاری توکنایزر و اعمال `chat_template` مدل |
| کانتینر و CI/CD | Docker (`rayproject/ray:2.44.1-py311-cpu`)، Docker Bake، GitHub Actions | بسته‌بندی چندمرحله‌ای و انتشار خودکار در `ghcr.io` |

---

## ساختار مخزن

```text
serve-api/
├── .github/workflows/
│   └── docker-publish.yml          # پایپ‌لاین CI/CD برای بیلد و انتشار در GHCR
├── docs/                           # مستندات جامع فنی پروژه
│   ├── README.md                   # نمای کلی و فهرست مستندات
│   ├── architecture.md             # معماری سیستم و نمودارها
│   ├── implementation-process.md   # روند پیاده‌سازی و تکامل کد
│   ├── technical-decisions.md      # تصمیمات فنی و ADRها
│   └── api-and-operations.md       # مرجع API، تنظیمات و راهنمای اجرا
├── deployments/
│   ├── __init__.py
│   └── qwen_deployment.py          # تعریف Deployment در Ray Serve و اتصال به FastAPI/vLLM
├── models/
│   ├── __init__.py
│   ├── chat_completion_request.py  # اسکیمای درخواست /v1/chat/completions
│   ├── completion_request.py       # اسکیمای درخواست /v1/completions
│   ├── generate_request.py         # اسکیمای درخواست /generate
│   └── responses.py                # اسکیماهای پاسخ استاندارد و سلامت سرویس
├── routes/
│   ├── __init__.py
│   ├── dependencies.py             # توابع Dependency Injection از app.state
│   ├── health.py                   # مسیرهای بررسی سلامت (/ و /health)
│   └── inference.py                # مسیرهای استنتاج و لیست مدل‌ها
├── services/
│   ├── __init__.py
│   └── vllm_service.py             # لایه سرویس و رپر AsyncLLMEngine و AutoTokenizer
├── app.py                          # کارخانه ساخت FastAPI (create_app)
├── config.py                       # تنظیمات مبتنی بر متغیرهای محیطی (Settings)
├── main.py                         # نقطه ورود اجرای محلی Ray Serve
├── pyproject.toml                  # متادیتای پروژه، محدودیت‌ها و overrideهای PyTorch CPU
├── uv.lock                         # فایل قفل دقیق تمام وابستگی‌ها
├── Dockerfile                      # ساخت تصویر چندمرحله‌ای CPU
├── docker-bake.hcl                 # تعریف هدف بیلد برای Docker Buildx Bake
├── .dockerignore                   # مستثنی‌کردن فایل‌های غیرضروری از کانتکس Docker
├── README.md                       # معرفی سریع و راهنمای شروع به کار
└── ai-usage.md                     # گزارش تغییرات انجام‌شده با کمک هوش مصنوعی
```

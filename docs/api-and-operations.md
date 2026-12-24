# مرجع API، پیکربندی و عملیات (API & Operations)

این سند راهنمای جامع کار با Endpointهای سرویس، قوانین اعتبارسنجی ورودی/خروجی، متغیرهای پیکربندی محیطی و روش‌های اجرای محلی و کانتینری است.

---

## ۱. پیکربندی (متغیرهای محیطی)

تمام تنظیمات در کلاس `Settings` در [config.py](../config.py) تعریف شده‌اند و از طریق متغیرهای محیطی قابل تغییر هستند:

| متغیر محیطی | مقدار پیش‌فرض | محدودیت / نوع | توضیح |
| --- | --- | --- | --- |
| `APP_TITLE` | `Qwen Serve API` | `str` | عنوان سرویس در مستندات OpenAPI |
| `APP_VERSION` | `0.1.2` | `str` | نسخه گزارش‌شده در OpenAPI |
| `MODEL_ID` | `Qwen/Qwen2.5-0.5B-Instruct` | `str` | شناسه مدل HuggingFace یا مسیر محلی مدل |
| `MODEL_OWNED_BY` | `qwen` | `str` | مقدار فیلد `owned_by` در `/v1/models` |
| `VLLM_DTYPE` | `bfloat16` | `str` | نوع داده وزن‌های مدل در vLLM |
| `VLLM_ENFORCE_EAGER` | `true` | `bool` (`1/true/yes/on`) | غیرفعال‌سازی CUDA Graph و اجرای eager |
| `VLLM_MAX_MODEL_LEN` | `2048` | `int` (`>= 1`) | حداکثر طول دنباله (Context Length) |
| `DEPLOYMENT_NAME` | `qwen_vllm_deployment` | `str` | نام Deployment در Ray Serve |
| `RAY_NUM_REPLICAS` | `1` | `int` (`>= 1`) | تعداد Replicaهای Ray Serve |
| `RAY_NUM_CPUS` | `4` | `float` (`> 0`) | تعداد CPU تخصیص‌یافته به هر Replica |
| `RAY_NUM_GPUS` | `0` | `float` (`>= 0`) | تعداد GPU تخصیص‌یافته به هر Replica |
| `SERVE_HOST` | `0.0.0.0` | `str` | آدرس IP شنود HTTP در `main.py` |
| `SERVE_PORT` | `8000` | `int` (`1..65535`) | پورت HTTP سرویس در `main.py` |

### متغیرهای محیطی سطح کانتینر (تنظیم‌شده در `Dockerfile`)

| متغیر | مقدار پیش‌فرض در ایمیج | توضیح |
| --- | --- | --- |
| `PATH` | `/opt/venv/bin:$PATH` | اولویت‌دهی به محیط مجازی ساخته‌شده با `uv` |
| `PYTHONPATH` | `/app` | مسیر ریشه ایمپورت ماژول‌های پروژه |
| `PYTHONUNBUFFERED` | `1` | ارسال بدون بافر لاگ‌ها به `stdout`/`stderr` |
| `PYTHONDONTWRITEBYTECODE` | `1` | عدم تولید فایل‌های `.pyc` |
| `TORCH_COMPILE_DISABLE` | `1` | غیرفعال‌کردن `torch.compile` در اجرای CPU |
| `VLLM_TARGET_DEVICE` | `cpu` | انتخاب بک‌اند CPU برای vLLM |
| `VLLM_CPU_KVCACHE_SPACE` | `2` | حافظه KV Cache بر حسب گیگابایت |
| `VLLM_CPU_OMP_THREADS_BIND` | `nobind` | جلوگیری از قفل‌کردن Threadهای OpenMP روی هسته‌های خاص |

---

## ۲. مرجع Endpointها

پس از اجرای سرویس، مستندات تعاملی نیز در مسیرهای زیر در دسترس است:

- **Swagger UI:** `/docs`
- **ReDoc:** `/redoc`
- **OpenAPI Schema:** `/openapi.json`

### ۲.۱. بررسی سلامت (`GET /` و `GET /health`)

وضعیت سرویس و شناسه مدل فعال را برمی‌گرداند.

- **پاسخ نمونه (`200 OK`):**

  ```json
  {
    "status": "ok",
    "model": "Qwen/Qwen2.5-0.5B-Instruct"
  }
  ```

### ۲.۲. فهرست مدل‌ها (`GET /v1/models`)

فهرست مدل‌های در دسترس را در قالب سازگار با OpenAI برمی‌گرداند.

- **پاسخ نمونه (`200 OK`):**

  ```json
  {
    "object": "list",
    "data": [
      {
        "id": "Qwen/Qwen2.5-0.5B-Instruct",
        "object": "model",
        "created": 1735000000,
        "owned_by": "qwen"
      }
    ]
  }
  ```

### ۲.۳. تولید متن ساده (`POST /generate`)

مسیر سبک برای تولید متن از روی یک پرامپت خام.

- **بدنه درخواست (`GenerateRequest`):**

  | فیلد | نوع | پیش‌فرض | محدودیت |
  | --- | --- | --- | --- |
  | `prompt` | `string` | الزامی | متن ورودی |
  | `max_new_tokens` | `int` | `64` | `1 <= value <= 64` |
  | `temperature` | `float` | `0.7` | `0.0 <= value <= 2.0` |

- **درخواست نمونه:**

  ```bash
  curl -X POST http://localhost:8000/generate \
    -H "Content-Type: application/json" \
    -d '{"prompt": "Explain Ray Serve in one sentence:", "max_new_tokens": 48, "temperature": 0.7}'
  ```

- **پاسخ (`GenerateResponse`):** `{"text": "..."}`

### ۲.۴. تکمیل متن استاندارد OpenAI (`POST /v1/completions`)

- **بدنه درخواست (`CompletionRequest`):**

  | فیلد | نوع | پیش‌فرض | محدودیت |
  | --- | --- | --- | --- |
  | `model` | `string` | مقدار `MODEL_ID` | شناسه مدل |
  | `prompt` | `string \| list[string]` | الزامی | در صورت ارسال لیست، نباید خالی باشد (فعلاً اولین آیتم پردازش می‌شود) |
  | `max_tokens` | `int` | `64` | `1 <= value <= 512` |
  | `temperature` | `float` | `0.7` | `0.0 <= value <= 2.0` |
  | `top_p` | `float` | `1.0` | `0.0 < value <= 1.0` |

- **درخواست نمونه:**

  ```bash
  curl -X POST http://localhost:8000/v1/completions \
    -H "Content-Type: application/json" \
    -d '{
      "model": "Qwen/Qwen2.5-0.5B-Instruct",
      "prompt": "The capital of Iran is",
      "max_tokens": 32,
      "temperature": 0.2
    }'
  ```

- **ساختار پاسخ (`CompletionResponse`):** شامل `id` (با پیشوند `cmpl-`)، `object: "text_completion"`، `created`، `model`، آرایه `choices` و آبجکت `usage` (`prompt_tokens`، `completion_tokens`، `total_tokens`).

### ۲.۵. تکمیل چت استاندارد OpenAI (`POST /v1/chat/completions`)

پیام‌ها را با `tokenizer.apply_chat_template` قالب‌بندی کرده و پاسخ دستیار را تولید می‌کند.

- **بدنه درخواست (`ChatCompletionRequest`):**

  | فیلد | نوع | پیش‌فرض | محدودیت |
  | --- | --- | --- | --- |
  | `model` | `string` | مقدار `MODEL_ID` | شناسه مدل |
  | `messages` | `list[ChatMessage]` | الزامی | حداقل ۱ پیام؛ هر پیام شامل `role` (`min_length=1`) و `content` (`string`) |
  | `max_tokens` | `int` | `64` | `1 <= value <= 512` |
  | `temperature` | `float` | `0.7` | `0.0 <= value <= 2.0` |
  | `top_p` | `float` | `1.0` | `0.0 < value <= 1.0` |

- **درخواست نمونه:**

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

- **ساختار پاسخ (`ChatCompletionResponse`):** شامل `id` (با پیشوند `chatcmpl-`)، `object: "chat.completion"`، `created`، `model`، آرایه `choices` (با `message.role = "assistant"`) و `usage`.

### ۲.۶. وضعیت خطای سرویس

- **422 Unprocessable Entity:** در صورت نقض قوانین Pydantic (مثلاً `messages` یا `prompt` لیست خالی، یا خارج‌بودن `max_tokens` و `temperature` از بازه مجاز).
- **503 Service Unavailable:** در صورتی که `app.state.vllm_service` هنوز مقداردهی نشده باشد (`"Inference engine is not initialized"`).

---

## ۳. راهنمای اجرا و استقرار

### ۳.۱. اجرای محلی (فقط Linux `x86_64`)

```bash
uv sync
uv run serve run main:entrypoint
```

یا با اسکریپت مستقیم:

```bash
uv run python main.py
```

### ۳.۲. اجرا با Docker

ساخت و اجرای تصویر محلی:

```bash
docker build -t serve-api:latest .
docker run --rm -p 8000:8000 -p 8265:8265 serve-api:latest
```

یا با Docker Bake:

```bash
APP_VERSION=0.1.2 docker buildx bake
```

پورت‌های اکسپوزشده در تصویر Docker:

- `8000`: API HTTP (Ray Serve Proxy)
- `6379`: Ray GCS
- `8265`: Ray Dashboard
- `10001`: Ray Client

### ۳.۳. نکات استقرار روی Kubernetes (`RayService`)

در استفاده از این ایمیج درون کلاستر Kubernetes با KubeRay (`RayService`):

- نیاز به `initContainers` برای نصب وابستگی‌ها یا مانت‌کردن سورس از طریق `ConfigMap` نیست؛ کافی است تصویر کانتینر ساخته/منتشرشده به پاد `ray-head` (و workerها در صورت چندگرهی‌بودن) داده شود.
- در تنظیمات `serveConfigV2`، مسیر ورود باید `import_path: main:entrypoint` (یا `deployments:entrypoint`) تنظیم شود.
- تنظیمات مدل و منابع را می‌توان مستقیماً از طریق متغیرهای محیطی کانتینر (`MODEL_ID`، `RAY_NUM_CPUS`، `VLLM_CPU_KVCACHE_SPACE` و غیره) پیکربندی کرد.
- نکته مهم درباره منابع: مقدار پیش‌فرض `RAY_NUM_CPUS` برابر `4` و `VLLM_CPU_KVCACHE_SPACE` برابر `2` (گیگابایت) است؛ بنابراین محدودیت CPU و RAM پاد در Kubernetes باید متناسب با مجموع این مقادیر و حافظه مورد نیاز وزن‌های مدل در نظر گرفته شود.

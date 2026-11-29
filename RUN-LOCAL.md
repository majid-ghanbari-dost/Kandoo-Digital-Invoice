# RUN-LOCAL — راهنمای اجرای محلی مخزن Python کندو (فاکتور دیجیتال)

> اجرای دستورهای محلی این راهنما توسط PY-A روی Linux / Python 3.11 و checkout `9392cb793e4df782de3252ffd46b6589163d25c4` انجام شد.
> این سند راهنمای محلی و معادل عملی گام‌های CI است، نه رونویسی دقیق فرمان‌های runner.
> برای فرمان‌های دقیق، مسیر artifactها و wrapperهای ویندوز، مرجع این workflowها هستند:
> `.github/workflows/python-tests.yml`، `.github/workflows/o15-extractor.yml` و
> `.github/workflows/windows-build.yml`.

## ۱. پیش‌نیازها

| مورد | نسخه | توضیح |
|---|---|---|
| Python | 3.11 یا 3.12 | CI هر دو را می‌سنجد (`ubuntu-24.04`) |
| git | هر نسخهٔ مدرن | |
| Tesseract | **لازم نیست** | مسیر Glyph بدون OCR سیستمی کار می‌کند؛ CI عمداً Tesseract نصب نمی‌کند |
| Windows 10/11 | اختیاری | فقط برای ساخت بستهٔ یک‌پوشهٔ PyInstaller (بخش ۶) |

- `requirements-extractor.txt` قفل‌های قطعی runtime است (Pillow 13.0.0، jsonschema 4.26.0).
- `requirements-extractor-dev.txt` علاوه بر آن pytest و PyInstaller را قفل می‌کند.
- این pinها محیط محلی را بازتولیدپذیر می‌کنند، اما قفل dependency مشترک با همهٔ CI نیستند.
  `python-tests.yml` مستقیماً `python -m pip install pytest Pillow 'jsonschema>=4.18,<5'` را اجرا می‌کند؛
  `o15-extractor.yml` از فایل pinned استفاده می‌کند؛ `windows-build.yml` همان dependencyها را
  با `pyinstaller==6.22.3` مستقیم نصب می‌کند. برای فرمان دقیق هر runner، خود workflow را بخوانید.
- فونت فارسیِ دارای ماسکِ مجزا برای ارقام ۰–۹ و ویرگول فقط برای harness ساختگیِ E-20 لازم است؛
  اگر فونت مناسب روی سیستم نباشد، همان harness پیام «blocked» می‌دهد و **هیچ فونتی دانلود نمی‌شود**.

## ۲. راه‌اندازی (یک بار)

```bash
git clone https://github.com/majid-ghanbari-dost/Kandoo-Digital-Invoice.git
cd Kandoo-Digital-Invoice
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-extractor-dev.txt
```

در PowerShell ویندوز:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-extractor-dev.txt
```

> پوشهٔ `.venv` در Git ثبت نمی‌شود (gitignore)؛ هر سیستمی آن را می‌سازد.

## ۳. تست‌ها (دودِ اصلی)

```bash
PYTHONPATH=src python -m pytest -q
```

در PowerShell: ابتدا `$env:PYTHONPATH="src"` سپس `python -m pytest -q`.
در CI ماتریس Python 3.11 و 3.12 همین فرمان را با `PYTHONPATH=src` اجرا می‌کند
(برای اجرای مستقیم harnessها `scripts` هم به مسیر اضافه می‌شود: `PYTHONPATH=src:scripts`).

## ۴. دودِ CLI (بدون هیچ دادهٔ واقعی)

```bash
PYTHONPATH=src python -m image_extraction_adapter.cli extract --help
PYTHONPATH=src python -m image_extraction_adapter.cli onboard --help
```

نمونهٔ ساختگیِ کاملِ استخراج (E-20 — **ساختگی/خیالی، نه اسکن واقعی**):

```bash
PYTHONPATH=src python scripts/run_e20_second_store.py \
  --report-json /tmp/e20-second-store-evidence.json \
  --report-md /tmp/e20-second-store-evidence.md
```

> دامنهٔ بررسی: E-71 و `verify_e72_cross_lane.py` ابزارهای دستی/محلی‌اند، نه gateهای ماتریس pytest.
> E-71 صریحاً synthetic است؛ `ACCEPT` در verifier مربوط به E-72 فقط تطبیق fixtureهای قراردادیِ
> ساختگی را می‌گوید، نه تأیید runtime یا countersignature از C# و PHP. O15 CI فرمان
> `run_order16_harness.py` و `verify_e72_vectors.py` را اجرا می‌کند؛ این‌ها بررسی‌های مرتبط اما متمایزند.
> PASS در ORDER 16 فقط دروازه‌های synthetic را می‌سنجد و پذیرش دادهٔ واقعی/اپراتوری E-70 یا E-74 نیست.

## ۵. harnessها و verifierهای اصلی

```bash
# ORDER 16 — همان harness منبعی O15 CI؛ خلاصه فقط synthetic است
PYTHONPATH=src:scripts python scripts/run_order16_harness.py \
  --summary-path /tmp/order16-harness-summary.json

# E-42 — دقت ساختگیِ چند layout (گزارش JSON و Markdown می‌سازد)
PYTHONPATH=src:scripts python scripts/run_e42_synthetic_accuracy_harness.py \
  --report-json /tmp/e42.json --report-md /tmp/e42.md

# E-71 — گزارش اعداد per-layout (هشدار صداقت: SYNTHETIC/FICTIONAL)
PYTHONPATH=src python scripts/run_e71_per_layout_report.py --output /tmp/e71-numbers.json

# E-72 — پذیرش cross-lane بردارهای Canonical Invoice (57/57 U7 + probeهای منفی)
PYTHONPATH=src python scripts/verify_e72_cross_lane.py --output /tmp/e72-acceptance.json
```

## ۶. بستهٔ ویندوز (اختیاری، فقط روی Windows)

```powershell
python -m pip install -r requirements-extractor-dev.txt
python -m PyInstaller --clean --noconfirm --onedir --console --name kandoo-extract `
  --distpath dist --paths src --paths scripts --collect-all jsonschema `
  --exclude-module PIL.AvifImagePlugin --exclude-module PIL._avif `
  --exclude-module PIL.ImageQt --exclude-module PIL.ImageWin `
  --exclude-module _hashlib --exclude-module _ssl --exclude-module ssl `
  --hidden-import run_name_cluster_experiment --hidden-import synthetic_thermal_invoice `
  scripts/windows_cli_entry.py
python scripts/copy_windows_bundle_data.py
python scripts/verify_windows_bundle.py --exe dist/kandoo-extract/kandoo-extract.exe `
  --report-json windows-build-evidence.json --report-md windows-build-evidence.md
```

همان مراحل در `.github/workflows/windows-build.yml` روی runner ویندوزِ GitHub اجرا می‌شود؛
خروجی `windows-build-evidence.json` شامل اندازهٔ بسته، زمان شروع و ترکیب فایل‌هاست.

## ۷. قواعد داده‌ای (حتماً رعایت شود)

- **دادهٔ واقعی هرگز وارد Git، CI یا artifact نمی‌شود**؛ نمونه‌های `samples/real-layout-fictional/`
  و fixtureهای `tests/` ساختگی/خیالی‌اند و برچسب صداقت خود را دارند.
- تصاویر واقعی صرفاً روی سیستم مالک می‌مانند (gitignore)؛ هر گزارشِ ترکیبی فقط aggregate باشد.
- هیچ فونت/مدل/OCR از اینترنت دانلود نمی‌شود مگر با پینِ صریح (مثل N-01 با مدل Tesseract پین‌شده).

## ۸. عیب‌یابی سریع

| نشانه | علت محتمل | راه‌حل |
|---|---|---|
| `ModuleNotFoundError: image_extraction_adapter` | `PYTHONPATH` تنظیم نیست | `PYTHONPATH=src` را مثل بخش ۳ اضافه کنید |
| E-20 با پیام blocked خارج شد | فونت فارسیِ دارای ماسک مجزا روی سیستم نیست | فقط همان harness محدود می‌شود؛ بقیهٔ تست‌ها سبز می‌مانند |
| خطای `TemplateLeakageError` | تصویر ارزیابی با منبع templateبانک یکی است | نمونهٔ ارزیابی نباید از دادهٔ آموزش بانک باشد ( محافظ leakage ) |
| بستهٔ ویندوز بالا نمی‌آید | `copy_windows_bundle_data.py` اجرا نشده | بخش ۶ را کامل و به‌ترتیب اجرا کنید |

هر ادعای خطا در issue/PR باید با **اولین خطای تحت‌الفظی** همراه باشد (OPERATING-RULES قانون ۷).

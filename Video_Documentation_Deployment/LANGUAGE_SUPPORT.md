# Multi-Language Support Guide

## Overview

The Video Documentation Project now supports **multiple languages** for both OCR (text extraction) and transcription (audio-to-text):

- 🇮🇳 **Hindi** (हिंदी)
- 🇮🇳 **Marathi** (मराठी)  
- 🇬🇧 **English**

---

## OCR Language Support

### Current Configuration

In [`settings.json`](file:///c:/Users/Pradeep/Desktop/Itsm/test%20or%20del/Video_Documentation_Project/config/settings.json#L18-L22):

```json
"ocr_languages": ["en", "hi", "mr"]
```

**Language Codes**:
- `"en"` - English
- `"hi"` - Hindi (हिंदी)
- `"mr"` - Marathi (मराठी)

### How It Works

EasyOCR will automatically detect and extract text in **all specified languages** from screenshots. If your video contains:
- Commands in English
- Comments in Hindi
- UI text in Marathi

EasyOCR will recognize all three simultaneously!

### First-Time Setup

When you first run the application with Hindi/Marathi support, EasyOCR will download the language models:

```
Initializing EasyOCR... (this may take a moment)
Downloading Hindi model...
Downloading Marathi model...
```

This is a **one-time download** and will be cached for future use.

---

## Transcription Language Support

### Current Configuration

```json
"transcription": {
    "engine": "whisper",
    "whisper_model": "base"
}
```

### How It Works

**Whisper automatically detects the spoken language** in your video! It supports:
- Hindi (हिंदी)
- Marathi (मराठी)
- English
- Code-switched audio (mixing multiple languages)

**No additional configuration needed** - Whisper will automatically transcribe whatever language is being spoken.

### Model Recommendations

For **best accuracy with Hindi and Marathi**, consider using a larger model:

```json
"whisper_model": "medium"  // or "large-v2" for highest accuracy
```

**Trade-offs**:
| Model | Speed | Accuracy (Hindi/Marathi) | Size |
|-------|-------|--------------------------|------|
| `tiny` | ⚡⚡⚡⚡ | ⭐⭐ | ~75 MB |
| `base` | ⚡⚡⚡ | ⭐⭐⭐ | ~145 MB |
| `small` | ⚡⚡ | ⭐⭐⭐⭐ | ~465 MB |
| `medium` | ⚡ | ⭐⭐⭐⭐⭐ | ~1.5 GB |
| `large-v2` | 🐌 | ⭐⭐⭐⭐⭐ | ~3 GB |

---

## Example Output

### Mixed Language Video

**Video contains**:
- Hindi narration: "अब मैं kubectl का उपयोग करूंगा"
- English commands: `kubectl get pods`
- Marathi comments on screen: "हे pod चालू आहे"

**Output Document**:

```
## Segment 1: 0s - 60s

### Screenshot
[Image with mixed text]

### Detected Commands
$ kubectl get pods -n production

### OCR Text (On-Screen Content)
kubectl get pods
हे pod चालू आहे
Status: Running

### Transcription (0s - 60s)
"अब मैं kubectl का उपयोग करूंगा to check the running pods"
```

---

## Adding More Languages

### For OCR

To add more languages, update `settings.json`:

```json
"ocr_languages": ["en", "hi", "mr", "ta", "te"]
```

**Available Languages** (partial list):
- `"hi"` - Hindi
- `"mr"` - Marathi  
- `"ta"` - Tamil
- `"te"` - Telugu
- `"bn"` - Bengali
- `"gu"` - Gujarati
- `"kn"` - Kannada
- `"ur"` - Urdu

See [EasyOCR documentation](https://www.jaided.ai/easyocr/) for the full list.

### For Transcription

**No configuration needed!** Whisper supports 99+ languages automatically, including all Indian languages.

---

## Performance Tips

### Optimize for Speed

If processing is slow with multiple OCR languages:

1. **Reduce OCR languages** to only what you need:
   ```json
   "ocr_languages": ["en"]  // English only
   ```

2. **Use smaller Whisper model**:
   ```json
   "whisper_model": "tiny"  // Fastest
   ```

3. **Disable OCR** if you only need transcription:
   ```json
   "ocr_enabled": false
   ```

### Optimize for Accuracy

For maximum accuracy in Hindi/Marathi:

1. **Use larger Whisper model**:
   ```json
   "whisper_model": "large-v2"
   ```

2. **Keep all OCR languages enabled**:
   ```json
   "ocr_languages": ["en", "hi", "mr"]
   ```

3. **Ensure high-quality video**:
   - Clear audio (minimal background noise)
   - Readable text on screen (high resolution)
   - Good lighting in terminal windows

---

## Testing Multi-Language Support

### Step 1: Verify OCR Languages

Create a test image with Hindi/Marathi text and run:

```powershell
python tests\test_selective_ocr.py
```

### Step 2: Process a Video

Place a video with Hindi/Marathi audio in `inputs/` and run:

```powershell
python main.py
```

### Step 3: Check Output

Open the generated DOCX and verify:
- [ ] Hindi/Marathi text is correctly extracted in OCR sections
- [ ] Transcription includes Hindi/Marathi speech
- [ ] Mixed language content is properly handled

---

## Common Issues

### OCR Not Detecting Hindi/Marathi

**Solution**: Make sure EasyOCR models are downloaded:
```powershell
python -c "import easyocr; reader = easyocr.Reader(['en', 'hi', 'mr'])"
```

### Transcription in Wrong Language

**Solution**: Whisper should auto-detect, but if it fails:
- Use a larger model (`medium` or `large-v2`)
- Ensure audio quality is good
- Check that speech is clear and audible

### Slow Processing

**Solution**: 
- Use `"whisper_model": "tiny"` for faster processing
- Reduce `ocr_languages` to only needed languages
- Reduce `frame_interval_seconds` to capture fewer screenshots

---

## Summary

✅ **Hindi and Marathi support is now enabled** for both OCR and transcription!

**Key Points**:
- OCR supports English, Hindi, and Marathi simultaneously
- Whisper transcription auto-detects all languages including Hindi/Marathi
- Use larger models (`medium` or `large-v2`) for better accuracy with Indian languages
- First run will download language models (one-time only)

Your documentation tool is now ready to handle multilingual DevOps training videos! 🎉

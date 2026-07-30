# Developer Documentation

Run checks before committing:

```bash
python -m compileall studio app.py launch.py
python -m pytest tests
python -m json.tool CosyVoice2_Ultra_Colab.ipynb >/dev/null
```

Keep all new features inside the studio layer. Do not edit `official/CosyVoice` unless upstream compatibility absolutely requires a documented adapter workaround.

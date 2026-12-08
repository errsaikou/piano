@echo off
title Push Updates to GitHub Pages
cd /d "%~dp0"

echo [1/3] Updating score manifest (index.json)...
python -c "import os, json; d=os.path.join(os.getcwd(),'\u66f2\u8c31'); files=sorted(f for f in os.listdir(d) if f.lower().endswith('.json') and f.lower()!='index.json'); open(os.path.join(d,'index.json'),'w',encoding='utf-8').write(json.dumps(files,ensure_ascii=False,indent=2)+'\n'); print('  Scores:', len(files))"

echo [2/3] Committing changes...
git add -A
git commit -m "update piano app and scores"

echo [3/3] Pushing to GitHub...
git push origin main

echo.
echo Done! Wait ~30-60s and reopen the app on your phone.
pause

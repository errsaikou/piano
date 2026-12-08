@echo off
title Update Score Manifest
cd /d "%~dp0"

python -c "import os, json; d=os.path.join(os.getcwd(),'\u66f2\u8c31'); files=sorted(f for f in os.listdir(d) if f.lower().endswith('.json') and f.lower()!='index.json'); open(os.path.join(d,'index.json'),'w',encoding='utf-8').write(json.dumps(files,ensure_ascii=False,indent=2)+'\n'); print('Updated index.json with', len(files), 'scores')"

echo.
echo Done! Now upload or push the folder to update your phone.
pause

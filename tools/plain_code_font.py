"""Takes the joined-up symbols out of the code font, so => and <= look like what's in the file.

    uv run --no-project --with fonttools python tools/plain_code_font.py assets/fonts/jbmono-*.ttf
"""
import sys
from fontTools.ttLib import TTFont
for path in sys.argv[1:]:
    f = TTFont(path)
    gsub = f["GSUB"].table
    keep = [r for r in gsub.FeatureList.FeatureRecord if r.FeatureTag not in ("calt", "liga", "clig", "dlig")]
    index = {id(r): i for i, r in enumerate(keep)}
    old = gsub.FeatureList.FeatureRecord
    for script in gsub.ScriptList.ScriptRecord:
        for ls in [script.Script.DefaultLangSys] + [l.LangSys for l in script.Script.LangSysRecord]:
            if ls:
                ls.FeatureIndex = [index[id(old[i])] for i in ls.FeatureIndex if id(old[i]) in index]
                ls.FeatureCount = len(ls.FeatureIndex)
    gsub.FeatureList.FeatureRecord = keep
    gsub.FeatureList.FeatureCount = len(keep)
    f.save(path)
    print(path, "without joined symbols")

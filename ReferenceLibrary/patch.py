"""Offline installer for the Japanese reference library."""
import argparse, ast, hashlib, json, os, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
MOD = 'reference_library.py'
def digest(data):
    return hashlib.sha256(data).hexdigest()

def wire(s):
    import re
    if not all(t in s for t in ('GPT_dropdown.change(', 'SoVITS_dropdown.change(', 'v3v4set', 'ref_text_free = gr.Checkbox(')):
        raise ValueError("不兼容的模型切换逻辑")
    old='reference_library.bind(reference_controls,'
    line=next(l for l in s.splitlines() if old in l)
    s=s.replace(line,line.rstrip()[:-1]+', target=text_language, chinese=i18n("中文"), gpt=GPT_dropdown, sovits=SoVITS_dropdown, supported=lambda: model_version not in v3v4set)')
    k=s.index('ref_text_free = gr.Checkbox(')
    s=s[:k]+s[k:].replace('value=False,','value=model_version not in v3v4set,',1)
    s,count=re.subn(r'\{"__type__": "update", (?:"value": False, )?"interactive": True if model_version not in v3v4set else False\}', '{"__type__": "update", "value": text_language == i18n("中文") and model_version not in v3v4set, "interactive": model_version not in v3v4set}',s)
    if count!=2:raise ValueError('模型更新控件不兼容')
    s=s.replace('GPT_dropdown.change(change_gpt_weights, [GPT_dropdown], [])','GPT_dropdown.change(change_gpt_weights, [GPT_dropdown], [], concurrency_id="ref_weights", concurrency_limit=1)')
    k=s.index('SoVITS_dropdown.change(')
    end=s.index('],',s.index('cfg_rate,',k))+2
    return s[:end]+' concurrency_id="ref_weights", concurrency_limit=1,'+s[end:]

def patch(raw, filename):
    s = raw.decode('utf-8-sig')
    eol = '\r\n' if '\r\n' in s else '\n'
    lines = s.splitlines(True)
    tree = ast.parse(s)
    def single(items):
        if len(items) != 1:
            raise ValueError(filename + ' 页面结构不兼容，未写入补丁。')
        return items[0]
    if 'reference_library' in s or 'reference_controls' in s:
        raise ValueError(filename + ' 已含相关修改，停止以保护原文件。')
    blocks = single([x for x in tree.body if isinstance(x,ast.With) and
                     'gr.Blocks(' in lines[x.lineno-1] and 'as app' in lines[x.lineno-1]])
    title = single([i for i,l in enumerate(lines) if '请上传并填写参考信息' in l and 'gr.Markdown' in l])
    if not blocks.lineno < title+1 < blocks.end_lineno:
        raise ValueError('无法定位参考区。')
    keys = {x.id for x in ast.walk(blocks) if isinstance(x,ast.Name) and isinstance(x.ctx,ast.Store)}
    needed = {'inp_ref','prompt_text','prompt_language','ref_text_free','inp_refs'}
    if not needed <= keys or 'i18n("日文")' not in s:
        raise ValueError(filename + ' 缺少兼容的日语控件。')
    indent = lines[title][:len(lines[title])-len(lines[title].lstrip())]
    extra = ', if_freeze' if 'if_freeze' in keys else ''
    lines.insert(blocks.end_lineno, '    reference_library.bind(reference_controls, inp_ref, prompt_text, prompt_language, ref_text_free, inp_refs, i18n("日文")'+extra+')'+eol)
    lines.insert(title+1, indent+'from GPT_SoVITS import reference_library'+eol+indent+'reference_controls = reference_library.controls()'+eol)
    new = wire(''.join(lines))
    compile(new,filename,'exec')
    return new.encode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8')

def write(p,data):
    if data is None:
        p.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data)
    try:
        if p.exists(): os.chmod(f.name,p.stat().st_mode)
        os.replace(f.name,p)
    finally:
        Path(f.name).unlink(missing_ok=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['install','uninstall','check'])
    ap.add_argument('--root',type=Path,default=HERE.parent)
    args=ap.parse_args()
    root=args.root.resolve()
    src=root/'GPT_SoVITS'
    backup=root/'.reference-library-backup-v1'
    manifest=backup/'state.json'
    names=['inference_webui.py','inference_webui_fast.py']
    if not (root/'webui.py').is_file() or not src.is_dir():
        raise ValueError('请把解压后的 ReferenceLibrary 文件夹放在 GPT-SoVITS 根目录，与 webui.py 同级。')
    if manifest.exists():
        state=json.loads(manifest.read_text(encoding='utf8'))
        if not set(state)<=set(names+[MOD]) or MOD not in state:
            raise ValueError('备份记录无效。')
        for n,h in state.items():
            if digest((src/n).read_bytes())!=h['after']:
                raise ValueError(n+' 安装后已被改动，请保留备份并手动合并，自动操作已停止。')
        if args.action!='uninstall':
            if digest((HERE/MOD).read_bytes())!=state[MOD]['after']:raise ValueError('请先运行卸载.bat 恢复原版，再运行安装.bat 升级。音频库会保留。')
            print('补丁已安装，文件校验通过。')
            return
        changes={n:((backup/n).read_bytes() if h['before'] else None) for n,h in state.items()}
        for n,b in changes.items():
            if b is not None and digest(b)!=state[n]['before']:raise ValueError('备份校验失败。')
    else:
        if args.action=='uninstall':raise ValueError('找不到此安装器的备份，未修改文件。')
        changes={n:patch((src/n).read_bytes(),n) for n in names if (src/n).is_file()}
        if not changes or (src/MOD).exists():raise ValueError('找不到兼容页面，或已有同名模块。')
        data=(HERE/MOD).read_bytes()
        compile(data,MOD,'exec')
        changes[MOD]=data
        print('检测通过：'+', '.join(changes))
        if args.action=='check':return
        (root/'参考音频库'/'示例角色').mkdir(parents=True,exist_ok=True)
    old={n:((src/n).read_bytes() if (src/n).exists() else None) for n in changes}
    if args.action=='install':
        backup.mkdir(exist_ok=True)
        for n,b in old.items():
            if b is not None:write(backup/n,b)
        state={n:dict(before=digest(old[n]) if old[n] is not None else None,after=digest(b)) for n,b in changes.items()}
    done=[]
    try:
        for n,b in changes.items():
            write(src/n,b)
            done.append(n)
        if args.action=='install':write(manifest,json.dumps(state).encode())
        else:manifest.unlink()
    except Exception:
        for n in reversed(done):write(src/n,old[n])
        raise
    print('已安装。添加参考音频并重新启动推理界面。' if args.action=='install' else '已恢复原始页面，参考音频库已保留。')
if __name__=='__main__':
    try:main()
    except Exception as err:
        print('操作失败：',err)
        sys.exit(1)

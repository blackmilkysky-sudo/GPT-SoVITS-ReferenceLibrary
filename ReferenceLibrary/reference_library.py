"""Local Japanese prompt presets shared by both inference pages."""
from pathlib import Path

import gradio as gr
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1] / "参考音频库"


def catalog():
    roles = {}
    if not ROOT.is_dir():
        return roles
    for role in sorted(ROOT.iterdir()):
        if role.name.startswith(".") or not role.is_dir() or role.resolve().parent != ROOT.resolve():
            continue
        items = {}
        for audio in sorted(role.glob("*.wav")):
            text = audio.with_suffix(".txt")
            if not text.is_file() or audio.is_symlink() or text.is_symlink():
                continue
            try:
                line = text.read_text(encoding="utf-8-sig").strip()
                if line and 3 <= sf.info(str(audio)).duration <= 10:
                    items[audio.stem] = (str(audio), line)
            except (OSError, UnicodeError, RuntimeError):
                continue
        if items:
            roles[role.name] = items
    return roles


IDS = dict(zip("立华奏 朱比华 穗乃夏 爱乃 阳彩 小咏 六花 葛笼 文弥 垒 玖琉未".split(),
               "kanade spica honoka aino hiiro koyomi rikka tsuzura fumiya rui kurumi".split()))


def weights(name):
    ident = IDS.get(name, name)
    if not ident or not ident.isascii() or not ident.replace("_", "").isalnum():
        return None
    base = ROOT.parent
    gpt = Path("GPT_weights_v2Pro") / (ident + "_full-e15.ckpt")
    import re
    matches = [p for p in (base / "SoVITS_weights_v2Pro").glob(ident + "_full_e8_s*.pth")
               if re.fullmatch(ident + r"_full_e8_s[0-9]+\.pth", p.name) and p.is_file()]
    if len(matches) != 1 or not (base / gpt).is_file():
        return None
    return gpt.as_posix(), matches[0].relative_to(base).as_posix()


def controls():
    with gr.Row():
        role = gr.Dropdown(label="参考角色", choices=list(catalog()), value=None, interactive=True,
                           info="自动切换成对的 v2Pro 权重。等待模型加载完成后合成。")
        mood = gr.Dropdown(label="情绪与语气", choices=[], value=None, interactive=True,
                           info="更换语气保留无参考文本开关。中文默认开启，日文关闭。")
        refresh = gr.Button("刷新参考库", scale=0, min_width=115)
    return role, mood, refresh


def bind(controls_, audio, text, language, free, auxiliary, japanese, freeze=None, *,
         target, chinese, gpt, sovits, supported):
    role, mood, refresh = controls_
    outputs = [audio, text, language, auxiliary]
    if freeze is not None:
        outputs.append(freeze)

    def mode(lang):
        if not supported():
            return False
        return lang == chinese if lang in (chinese, japanese) else gr.skip()

    def values(pair):
        return [*pair, japanese, None] + ([False] if freeze is not None else [])

    def choose_role(name, lang):
        entries = catalog().get(name, {})
        first = next(iter(entries), None)
        if not first:
            return [gr.update(choices=[], value=None), None, "", gr.skip(), None] + (
                [False] if freeze is not None else []) + [gr.skip()] * 3
        pair = weights(name)
        if not pair:
            gr.Warning("未找到唯一完整的 " + name + " 权重对。仅切换参考音，模型仍为原角色。")
        return [gr.update(choices=list(entries), value=first), *values(entries[first]),
                (lang == chinese if pair else mode(lang)), *(pair or (gr.skip(), gr.skip()))]

    def choose_mood(name, key):
        pair = catalog().get(name, {}).get(key)
        if not pair:
            gr.Warning("参考样本已移除或不可用，请刷新参考库。")
            return [gr.skip()] * len(outputs)
        return values(pair)

    def reload_list(name, key):
        roles = catalog()
        current = name if name in roles else None
        entries = roles.get(current, {})
        selected = key if key in entries else next(iter(entries), None)
        updates = [gr.update(choices=list(roles), value=current),
                   gr.update(choices=list(entries), value=selected)]
        return updates + (values(entries[selected]) if selected else [gr.skip()] * len(outputs))

    role.input(choose_role, [role, target], [mood, *outputs, free, gpt, sovits], queue=False)
    target.input(mode, [target], [free], queue=False)
    mood.input(choose_mood, [role, mood], outputs, queue=False)
    refresh.click(reload_list, [role, mood], [role, mood, *outputs], queue=False)

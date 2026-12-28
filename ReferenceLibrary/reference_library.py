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


def controls():
    with gr.Row():
        role = gr.Dropdown(label="参考角色", choices=list(catalog()), value=None, interactive=True,
                           info="请在上方选择对应的 GPT 和 SoVITS 权重。")
        mood = gr.Dropdown(label="情绪与语气", choices=[], value=None, interactive=True,
                           info="选择后填入日文参考，清空辅助音频并关闭无参考文本模式。")
        refresh = gr.Button("刷新参考库", scale=0, min_width=115)
    return role, mood, refresh


def bind(controls_, audio, text, language, free, auxiliary, japanese, freeze=None):
    role, mood, refresh = controls_
    outputs = [audio, text, language, free, auxiliary]
    if freeze is not None:
        outputs.append(freeze)

    def values(pair):
        if not pair:
            return [None, "", gr.update(), False, None] + ([False] if freeze is not None else [])
        return [*pair, japanese, False, None] + ([False] if freeze is not None else [])

    def choose_role(name):
        entries = catalog().get(name, {})
        first = next(iter(entries), None)
        return [gr.update(choices=list(entries), value=first), *values(entries.get(first))]

    def choose_mood(name, key):
        pair = catalog().get(name, {}).get(key)
        if not pair:
            gr.Warning("参考样本已移除或不可用，请刷新参考库。")
        return values(pair)

    def reload_list(name, key):
        roles = catalog()
        current = name if name in roles else None
        entries = roles.get(current, {})
        selected = key if key in entries else next(iter(entries), None)
        updates = [gr.update(choices=list(roles), value=current),
                   gr.update(choices=list(entries), value=selected)]
        if not name:
            return updates + [gr.update() for _ in outputs]
        return updates + values(entries.get(selected))

    role.input(choose_role, [role], [mood, *outputs], queue=False)
    mood.input(choose_mood, [role, mood], outputs, queue=False)
    refresh.click(reload_list, [role, mood], [role, mood, *outputs], queue=False)

"""An offline Russian view of the paired comparison and exact evidence ranges."""
import argparse
from html import escape

from nq_200 import load, require
from . import OUT
from .design import PREV
from .paired import ARMS, MODELS

TITLE = ("Без проверки", "Предложение", "С соседями", "Весь абзац")
CSC = """
*{box-sizing:border-box}body{max-width:1024px;margin:auto;padding:3vw 4vw 3em;background:#fffdf8;
font:17px/1.5 -apple-system,BlinkMacSystemFont,Arial,sans-serif;color:#1c2c2a}
header{border-top:5px solid #183c39;padding-top:1em}h1,h2,p{margin:0 0 .7em}
h1{font:600 clamp(30px,5.1vw,50px)/1.1 Georgia,serif;letter-spacing:-.03em}
h2{font-size:1.28em}p{max-width:79ch}.intro{font-size:1.1em}
aside{text-transform:uppercase;color:#106354;font-weight:650;font-size:.77em;letter-spacing:.1em;margin-bottom:1em}
section,footer{border-top:1px solid #b5bdb9;margin-top:1.4em;padding-top:1em}
small,footer,.legend{color:#455652;font-size:.88em}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;margin:.75em 0;font-size:.91em}
th,td{text-align:right;padding:.45em .38em;border-bottom:1px solid #e1e5de;vertical-align:middle}
th{font-size:.86em;color:#42534f}td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){text-align:left}
td:nth-child(2){width:29%}tr:nth-child(3){background:#edf3ed}b.g{color:#096350}b.r{color:#a43922}
i{display:inline-block;height:.84em;background:#aaafa7}i.g{background:#11765c}i.r{background:#c04b30}
details{margin:.65em 0;background:#f5f3eb;padding:.85em}summary{cursor:pointer;font-weight:650}
details p{margin:.8em 0 .3em}mark{background:#bde4d7;color:#193a31}.adjacent{background:#f8e4b9}
a{color:#156552} @media(max-width:670px){body{font-size:15px}th:nth-child(2),td:nth-child(2){display:none}
td,th{padding:.4em .15em}table{font-size:.87em}td:first-child{max-width:8em}}
@media print{body{padding:0;font-size:11pt}section,details{break-inside:avoid}*{-webkit-print-color-adjust:exact}}
"""


def panel(model, data):
    arms = data["arms"]
    lines = []
    for a, name in zip(ARMS, TITLE):
        r = arms[a]["main"]
        good, harm, unclear = (r["support"][v] for v in "SNU")
        bar = "".join(f'<i class="{color}" style="width:{n/2}%"></i>'
                      for color, n in zip("gru", (good, harm, unclear)))
        lines.append(f'<tr><td>{name}</td><td aria-hidden="true">{bar}</td>'
                     f'<td>{r["delivered"]}</td><td><b class="g">{good}</b></td>'
                     f'<td><b class="r">{harm}</b></td><td>{unclear}</td>'
                     f'<td>{r["benefit"]}</td></tr>')
    s = data["selection"]
    eq = data["comparisons"]["paragraph-neighbors"]
    one, wide = (arms[a]["eligible"]["S"] for a in ("sentence", "neighbors"))
    return f"""<section><h2>Qwen2.5 {model.upper()}</h2>
<table><thead><tr><th>Что проверяли</th><th>Из 200 вопросов</th><th>Выдано</th>
<th>Есть<br>опора</th><th>Нет<br>опоры</th><th>Спорно</th><th>Точные<br>с опорой</th></tr></thead>
<tbody>{''.join(lines)}</tbody></table>
<p>Модель указала допустимый номер в {s['valid']} случаях из {s['n']}.
До фильтрации выбранное предложение подтверждало ответ в {one} случаях,
а фрагмент с соседями в {wide}. В {eq['identical']} случаях фрагмент
с соседями уже включал весь абзац.</p></section>"""


def example(model, k, title, selections, docs, decisions):
    loc = selections[model]["main/"+k]
    doc = docs[loc["pid"]]
    parts = []
    for i, (a, b) in enumerate(loc["spans"], 1):
        text = escape(doc["body"][a:b])
        if i == loc["choice"]:
            text = f'<mark>{text}</mark>'
        elif abs(i-loc["choice"]) == 1:
            text = f'<span class="adjacent">{text}</span>'
        parts.append(text)
    verdict = {"S": "выдан", "N": "отклонён", "U": "не выдан из-за неопределённости"}
    views = [decisions[model, k, a] for a in ARMS[1:]]
    statuses = " · ".join(f"{name} — {verdict[v['verdict']]}" for name, v in zip(TITLE[1:], views))
    url = escape(doc["locators"][0]["url"])
    return f"""<details><summary>{model.upper()} · {title}</summary>
<p>Ответ — <strong>{escape(views[0]['answer'])}</strong>. Модель выбрала предложение № {loc['choice']}.</p>
<p lang="en">{' '.join(parts)}</p><p>{statuses}.</p>
<a href="{url}">Версия статьи в наборе данных</a></details>"""


def summary(metrics):
    selections = load(OUT / "selections.json")
    docs = load(PREV / "passages.json")
    decisions = {(r["model"], r["k"], r["arm"]): r for r in load(OUT / "decisions.json")
                 if r["kind"] == "main"}
    examples = [("3b", "26566aeb85573aee", "Когда Брент Бэрри выиграл конкурс бросков сверху?"),
                ("7b", "26566aeb85573aee", "Тот же вопрос, другой выбор предложения"),
                ("3b", "5bc2f1a862c3709d", "При какой температуре вода превращается в пар?")]
    return f"""<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Сколько контекста нужно для проверки ответа?</title>
<style>{CSC}</style><body>
<header><aside>Second Brain · Natural Questions &nbsp; / &nbsp; 05</aside>
<h1>Сколько контекста нужно для проверки ответа?</h1>
<p class="intro">Соседние предложения помогали разобраться в отдельных ответах.
Устойчивого преимущества перед одним предложением по двум основным показателям мы не нашли.
Для проверки ответа я бы пока оставил весь абзац.</p></header>
<p>Сохранили 200 вопросов, ответы и ссылки из четвёртого эксперимента. Модель выбирала номер
предложения в своём источнике. Другая модель проверяла ответ по этому предложению,
по нему же с одним соседом с каждой стороны и по полному абзацу.</p>
<p class="legend">Цвет показывает, подтверждает ли <strong>полный абзац</strong> выданный ответ.
<b class="g">Зелёный</b> означает, что да, <b class="r">красный</b> — что нет.
Серый обозначает спорные случаи. Пустое место соответствует вопросам без ответа.
В последнем столбце дополнительно требуется совпадение с эталоном, доступным для 160 вопросов.</p>
{''.join(panel(m, metrics['models'][m]) for m in MODELS)}
<section><h2>Как это выглядит на примерах</h2>
<p>Раскройте пример. <mark>Зелёным</mark> выделено выбранное предложение,
<span class="adjacent">жёлтым</span> — соседние. Ниже указано решение проверяющей модели.</p>
{''.join(example(*item, selections, docs, decisions) for item in examples)}</section>
<section><h2>Что мы узнали</h2><p>У 7B соседние предложения помогли пропустить пять точных подтверждённых ответов,
но ещё четыре таких ответа проверка отклонила. У 3B выиграли два ответа и потеряли три.
Если требовать, чтобы и видимая цитата, и полный абзац подтверждали точный ответ,
результат 7B вырос с 28 до 33, а у 3B остался равным 20.</p>
<p>При проверке полного абзаца у 3B сохранилось 22 точных подтверждённых ответа из 27,
у 7B — 34 из 40. Порог 90% не прошёл ни один из трёх вариантов.
Следующий запланированный шаг — проверить поиск источников.</p>
<p>Это повторный анализ известной выборки. Поиск и сами ответы не менялись.
Для окончательной оценки потребуется новая выборка вопросов.</p></section>
<footer>Google Research Natural Questions и материалы участников Wikipedia ·
<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a> ·
<a href="REPORT.md">Отчёт</a> · <a href="TABLES.md">Все таблицы</a> ·
<a href="../../docs/ROADMAP.md">Дорожная карта</a></footer></body></html>
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    path = OUT / "report.ru.html"
    body = summary(load(OUT / "metrics.json"))
    if args.write and not path.exists():
        with path.open("x") as f:
            f.write(body)
    require(path.read_text() == body, "Summary drift")

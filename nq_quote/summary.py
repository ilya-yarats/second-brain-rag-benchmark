"""Generate a Russian offline summary from the same decisions as the report."""
import argparse
from html import escape
import re

from nq_200 import load, require
from . import OUT
from .tables import MODELS, percent

ORDER = ("base", "check", "ask", "literal", "verified")
LABELS = ("Ответ и ссылка", "Проверка абзаца", "Просьба о цитате",
          "Дословная цитата", "Проверка цитаты")
SHEET = """
*{box-sizing:border-box}body{margin:auto;padding:4vw 4vw 3em;max-width:1080px;background:#fffdf8;
font:17px/1.5 -apple-system,BlinkMacSystemFont,Arial,sans-serif;color:#212a29}
header{border-top:5px solid;padding-top:1em}h1,h2,p{margin:0 0 .65em}h1{font:600 clamp(31px,5.6vw,55px)/1.06
Georgia,serif;letter-spacing:-.03em;max-width:22ch}h2{font-size:1.32em;letter-spacing:-.02em}
section,details{margin-top:1.55em;border-top:1px solid #babeb4;padding-top:1em}
aside{letter-spacing:.1em;font-size:.74em;font-weight:650;color:#166457;text-transform:uppercase;margin-bottom:1em}
p{max-width:78ch}.lead{font-size:1.14em;max-width:70ch}strong{font-weight:650}
table{width:100%;border-collapse:collapse;font-size:.9em;font-variant-numeric:tabular-nums}
th,td{padding:.52em .38em;text-align:right;border-bottom:1px solid #e3e3d9}th:first-child,td:first-child{text-align:left}
th{color:#414e4d;font-size:.86em}td:first-child{width:26%}td:nth-child(2),th:nth-child(2){width:32%;text-align:left}
tr:nth-child(3) td{border-top:2px solid #aab2aa}tr:nth-child(2),tr:nth-child(5){background:#f0f2e9}
td i{display:inline-block;height:.8em;vertical-align:baseline}i.s{background:#147760}
i.n{background:#c14629}i.u{background:#aaaba3}.ntext{color:#a03c22}.stext{color:#11634e}
.small,footer{font-size:.86em;color:#485451}section p{margin-top:.65em}
footer{border-top:1px solid #babeb4;padding-top:1.2em;margin-top:2em}
a{color:#166457}summary{font-weight:650;cursor:pointer}
blockquote{margin:.6em 0 .7em;border-left:.25em solid #be553a;padding:.4em .9em;
font:italic 1.2em/1.4 Georgia,serif;background:#f8eee5}details p{margin-top:.8em}
@media(max-width:660px){body{font-size:15px}th:nth-child(2),td:nth-child(2){display:none}
table{font-size:.88em}td,th{padding:.4em .12em}td:first-child{width:29%}td:last-child{width:19%}}
@media print{body{padding:0;font-size:11pt}section,details{break-inside:avoid}*{-webkit-print-color-adjust:exact}}
"""


def panel(model, metrics):
    m = metrics["models"][model]
    rows = {k: m["arms"][k]["main"] for k in ORDER}
    original, final = rows["base"], rows["verified"]
    full = rows["check"]
    before, after = (percent(r["harm_per_delivery"]).replace(".", ",") for r in (original, final))
    bound = metrics["paired"]["models"][model]["primary"]
    a, b = bound["ci"]
    required = (9 * original["benefit"] + 9) // 10
    lines = []
    for name, row in zip(LABELS, rows.values()):
        s, n, u = (row["support"][k] for k in "SNU")
        bar = "".join(f'<i class="{label}" style="width:{value / 2}%"></i>'
                      for label, value in zip("snu", (s, n, u)))
        lines.append(f'<tr><td>{name}</td><td aria-hidden="true">{bar}</td>'
                     f'<td>{row["delivered"]}</td><td class="stext">{s}</td>'
                     f'<td class="ntext">{n}</td><td>{u}</td><td>{row["benefit"]}</td></tr>')
    return f"""<section><h2>Qwen2.5 {model.upper()}</h2>
<table><thead><tr><th>Вариант</th><th>Из 200 вопросов</th><th>Выдано</th>
<th>Есть<br>опора</th><th>Нет<br>опоры</th><th>Спорно</th><th>Точные<br>с опорой</th></tr></thead>
<tbody>{''.join(lines)}</tbody></table>
<p>После проверки цитаты осталось <strong>{final['benefit']} точных ответов с опорой</strong>.
При проверке абзаца их было <strong>{full['benefit']}</strong>.
Чтобы пройти заданный порог, нужно было получить хотя бы {required}.</p>
<p class="small">По сравнению с исходным вариантом число неподтверждённых ответов
сократилось на {-bound['count']} из 200. Парный 97,5%-й интервал для разницы
составляет [{a}, {b}]. Их доля среди выданных ответов снизилась с {before} до {after}.</p></section>"""


def empty_quotes(model, metrics):
    cases = metrics["models"][model]["empty_outputs"]["ask"]
    selected = [k for k, status in cases.items() if status == "inspect"]
    parsed = load(OUT / f"parsed-{model}.json")
    raw = {uid: r["raw"] for b in load(OUT / f"gen{model[0]}.json")["blocks"]
           for uid, r in b["results"].items()}
    for k in selected:
        row = parsed["empty/ask/" + k]
        require(row["status"] in {"malformed", "broken"} and
                re.search(r'"quote"\s*:\s*"[^"\s]', raw[row["uid"]]), "Inspect empty response")
    return len(selected)


def summary(metrics):
    k = "2c5063d7f2a60fdf"
    example = load(OUT / "parsed-3b.json")["main/ask/" + k]
    row, = [r for r in load(OUT / "outcomes.json") if r["model"] == "3b" and r["kind"] == "main"
            and r["k"] == k and r["arm"] == "verified"]
    require(example["answer"] == "8" and row["full"] == row["excerpt"] == "N", "Changed example")
    result = "пропустила этот ответ" if row["delivered"] else "остановила этот ответ"
    source = load(OUT / "passages.json")[example["pid"]]
    require(load(OUT / "key.json")[k]["answer"] == "eight", "Changed short answer")
    url = escape(source["locators"][0]["url"])
    top5 = metrics["retrieval"]["top5"]
    detail = " ".join(
        f"У {m.upper()} дословно совпали {v['arms']['literal']['main']['delivered']} "
        f"из {v['arms']['ask']['main']['delivered']} выданных цитат. Ещё в "
        f"{v['spacing_subset']['n']} случаях нашлась единственная последовательность с теми же "
        "словами и знаками препинания, но с другими пробелами."
        for m in MODELS for v in (metrics["models"][m],))
    for model in MODELS:
        m = metrics["models"][model]
        base, full = (m["arms"][arm]["main"] for arm in ("base", "check"))
        require(10 * full["benefit"] < 9 * base["benefit"] and
                full["support"]["N"] < base["support"]["N"], "Revisit paragraph summary")
        require(m["gates"]["harm_reduced"] and not m["gates"]["retains_benefit"] and
                m["gates"]["no_empty_deliveries"], "Revisit summary")
    return f"""<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Что даёт дословная цитата? · Natural Questions 04</title>
<style>{SHEET}</style><body>
<header><aside>Second Brain · Natural Questions &nbsp; / &nbsp; 04</aside>
<h1>Что даёт дословная цитата?</h1>
<p class="lead">Проверка полного абзаца сохранила больше точных ответов, чем проверка дословной цитаты.
Обе проверки сократили число неподтверждённых ответов. Ни одна не сохранила
заданные 90% точных ответов с опорой на источник.</p></header>
<p>Для каждого из 200 новых вопросов обе модели получили одинаковую пятёрку абзацев.
В первых двух строках модель даёт ответ и номер источника. В трёх следующих
она ещё и копирует цитату. Ответы 3B проверяет 7B, а ответы 7B проверяет 3B.</p>
<p class="small">Каждая полоса охватывает 200 вопросов. <b class="stext">Зелёный</b> означает,
что абзац подтверждает ответ, <b class="ntext">красный</b> — что подтверждения нет.
Серый обозначает спорные случаи. Пустое место соответствует вопросам без выданного ответа.
В последнем столбце учитываются только совпадения с эталоном среди 160 вопросов, где он есть.</p>
{''.join(panel(m, metrics) for m in MODELS)}
<section><h2>Что дала проверка смысла</h2>
<p>Из 84 дословных цитат 3B в 33 случаях даже весь абзац не подтверждал ответ.
После проверки смысла таких ответов осталось 3. У 7B уже на этапе дословного совпадения
было 0 таких случаев из 17. После проверки осталось всего 15 ответов из 200,
из них два спорных. Такую выборку нельзя считать доказательством безошибочности.</p></section>
<section><h2>Восемь серий или дата премьеры?</h2>
<p>На вопрос о числе серий в «Белой принцессе» 3B ответила «8». В эталоне то же число
записано словом <i lang="en">eight</i>. А вот что модель дословно скопировала из источника.</p>
<blockquote lang="en">{escape(example['quote'])}</blockquote>
<p>Здесь есть дата премьеры. Число серий не указано даже в полном абзаце.
Проверка смысла {result}. <a href="{url}">Версия статьи из набора данных</a></p></section>
<details open><summary>Где терялись цитаты</summary><p>{detail}
В Natural Questions пробелы часто отделяют запятые и точки от слов.
Эти наблюдения сделаны после прогона и не меняют результат.</p></details>
<details><summary>Как устроена проверка</summary>
<p>Поиск BM25 нашёл эталонный абзац в первой пятёрке для {top5} из 160 вопросов.
Ещё у 40 вопросов нет эталона на исходной странице. Две раздельные слепые оценки
учитывали сам вопрос, ответ, заголовок и текст. Разногласия остаются спорными.</p>
<p>Вариант с цитатой требует точного совпадения с фрагментом выбранного абзаца.
После этого другая модель видит только вопрос, ответ, заголовок и цитату.
В варианте с проверкой абзаца она видит его целиком. Инструкции для 3B и 7B различались.
Корректнее сравнивать изменения внутри каждой модели.</p>
<p>Без источников 3B попыталась дать цитату в {empty_quotes('3b', metrics)} случаях из 20,
а 7B в {empty_quotes('7b', metrics)} из 20. Проверки формата и номера источника
остановили все эти ответы. При пустом списке нельзя указать допустимый номер,
так что отсутствие выдач само по себе ничего не говорит об осторожности модели.</p></details>
<section><h2>Что стоит проверить дальше</h2>
<p>Пусть модель выбирает номер предложения, а программа сама берёт дословный текст.
Затем можно сравнить проверку одного предложения и проверку с соседним контекстом,
оставив исходные ответы неизменными. Так получится отделить ошибку копирования
от ошибки в подборе доказательства.</p></section>
<footer>Данные Google Research Natural Questions и материалы участников Wikipedia,
<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.
Отбор вопросов, разметка и расчёты описаны в <a href="REPORT.md">отчёте</a>.
<a href="TABLES.md">Все таблицы</a> · <a href="README.md">Воспроизведение</a></footer>
</body></html>
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    path = OUT / "report.ru.html"
    body = summary(load(OUT / "metrics.json"))
    if args.write and not path.exists():
        path.write_text(body)
    require(path.read_text() == body, "Summary drift")

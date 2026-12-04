"""Оценка по результатам процедур программы проверки.

Правила (см. program.md, раздел «Критерии оценки»):
- Результат процедуры: Пройдена (1.0), Частично (0.5), Не пройдена (0.0).
- Оценка риска: взвешенное среднее результатов процедур (вес: Критичная 3, Существенная 2, Обычная 1).
- Риск оценивается «Неэффективно», если не пройдена хотя бы одна процедура с весом «Критичная»,
  независимо от среднего значения.
- Иначе: среднее от 0.85 - «Эффективно», от 0.6 - «Требует улучшений», ниже - «Неэффективно».
- Общая оценка системы - худшая из оценок рисков с высоким исходным уровнем,
  а при их отсутствии - по взвешенному среднему всех процедур.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SCORE = {"Пройдена": 1.0, "Частично": 0.5, "Не пройдена": 0.0}
WEIGHT = {"Критичная": 3, "Существенная": 2, "Обычная": 1}
ORDER = ["Эффективно", "Требует улучшений", "Неэффективно"]


def read(name, root=ROOT):
    with open(Path(root) / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def grade(avg):
    if avg >= 0.85:
        return "Эффективно"
    if avg >= 0.6:
        return "Требует улучшений"
    return "Неэффективно"


def rate_risks(risks, procs, results):
    res = {r["proc_id"]: r["result"] for r in results}
    missing = [p["proc_id"] for p in procs if p["proc_id"] not in res]
    if missing:
        raise ValueError("Нет результата для процедур: " + ", ".join(missing))
    unknown = [v for v in res.values() if v not in SCORE]
    if unknown:
        raise ValueError("Неизвестный результат: " + ", ".join(sorted(set(unknown))))
    out = {}
    for risk in risks:
        items = [p for p in procs if p["risk_id"] == risk["risk_id"]]
        total_w = sum(WEIGHT[p["weight"]] for p in items)
        avg = sum(WEIGHT[p["weight"]] * SCORE[res[p["proc_id"]]] for p in items) / total_w
        critical_failed = [p["proc_id"] for p in items if p["weight"] == "Критичная" and res[p["proc_id"]] == "Не пройдена"]
        level = "Неэффективно" if critical_failed else grade(avg)
        out[risk["risk_id"]] = {"area": risk["area"], "avg": avg, "level": level,
                                "critical_failed": critical_failed, "inherent": risk["inherent_level"]}
    return out


def overall(rated):
    high = [v for v in rated.values() if v["inherent"] == "Высокая"]
    if high:
        return max((v["level"] for v in high), key=ORDER.index)
    return grade(sum(v["avg"] for v in rated.values()) / len(rated))


def render(rated, total):
    lines = ["# Оценка по результатам проверки", "", "| Риск | Область | Среднее | Оценка | Критичные не пройдены |", "|---|---|---|---|---|"]
    for rid, v in rated.items():
        lines.append(f"| {rid} | {v['area']} | {v['avg']:.2f} | {v['level']} | {', '.join(v['critical_failed']) or '-'} |")
    lines += ["", f"Общая оценка системы: **{total}**."]
    return "\n".join(lines) + "\n"


def main():
    rated = rate_risks(read("risks.csv"), read("procedures.csv"), read("results.csv"))
    total = overall(rated)
    (ROOT / "assessment.md").write_text(render(rated, total), encoding="utf-8")
    print(render(rated, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())

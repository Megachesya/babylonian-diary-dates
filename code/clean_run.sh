#!/bin/sh
# The clean run whose output is in expected_output.txt: a new folder, a new environment, only what requirements.txt asks for.
set -e
python3 -m venv venv && . venv/bin/activate && pip -q install -r requirements.txt
set -x
python date_diary.py --ebl "BM 41497" --explain
python date_diary.py --ebl "BM 47631" --top 3
python date_diary.py --records ../data/records.csv --fragment "BM 47631" --explain
python date_diary.py --ebl "BM 40079" --top 3 --engine 2
python date_diary.py --ebl "BM 45608" --top 3
python date_diary.py --text examples/fragment_translation.txt --top 3
python date_diary.py --records examples/my_entries.csv --from -330 --to -60 --top 3
python reproduce.py
python run_control.py quick

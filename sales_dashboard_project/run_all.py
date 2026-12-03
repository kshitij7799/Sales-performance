"""Run the whole analysis pipeline:  python run_all.py

Order: clean -> data dictionary -> KPIs -> EDA charts -> SQL analysis -> Excel workbook.
Then start the dashboard with:  streamlit run app/dashboard.py
"""
import time

from src import build_excel, cleaning, data_dictionary, eda, kpis, sql_analysis


def main() -> None:
    t0 = time.time()
    steps = [("Cleaning data", cleaning.main), ("Data dictionary", data_dictionary.main),
             ("KPIs", kpis.main), ("EDA charts", eda.main),
             ("SQL analysis", sql_analysis.main), ("Excel workbook", build_excel.main)]
    for i, (name, fn) in enumerate(steps, 1):
        print(f"\n=== Step {i}/{len(steps)}: {name} ===")
        fn()
    print(f"\nDone in {time.time() - t0:.1f}s. Outputs are in the 'outputs' folder.")
    print("Start the dashboard:  streamlit run app/dashboard.py")


if __name__ == "__main__":
    main()

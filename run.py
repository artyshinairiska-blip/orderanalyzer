
import pandas as pd
import config
import os
from src.analyzer import OrderAnalyzer


def main():
    analyzer = OrderAnalyzer(config)
    results = analyzer.process_all_files()
    successful_files = [r for r in results if r['status'] == 'success']
    failed_files = [r for r in results if r['status'] == 'error']
    print(f"Успешно обработано файлов: {len(successful_files)}")
    print(f"Ошибок при обработке: {len(failed_files)}")

    try:
        os.makedirs(config.REPORTS_DIR, exist_ok=True)
        report_path = os.path.join(config.REPORTS_DIR, config.REPORT_FILENAME)
        df_report = pd.DataFrame(results)
        df_report.to_csv(
            report_path,
            index=False,
            encoding='utf-8'
        )

        print(f"Отчёт успешно сохранён: {report_path}")

    except Exception as e:
        print(f"Ошибка при сохранении отчёта: {e}")


if __name__ == "__main__":
    main()
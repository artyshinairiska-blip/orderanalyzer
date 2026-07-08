import os
import pandas as pd
import logging


'''Для логирования'''
file_handler = logging.FileHandler('logs/errors.log', encoding='utf-8')
file_handler.setLevel(logging.ERROR)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
'''Для вывода на консоль'''
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('%(message)s'))

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)
logger.propagate = False

class OrderAnalyzer:
    def __init__(self, config):
        self.config = config
        self.data_dir = config.DATA_DIR
        self.status_column = 'status'
        self.delivered_status = 'Delivered'

    def load_file(self, filepath):
        try:
            df = pd.read_csv(filepath, encoding='utf-8')
            logger.info(f"Файл успешно загружен.")

            required_columns = {
                'order_id',
                'person_id',
                'order_date',
                'status',
                'total_amount',
                'currency',
                'payment_method',
                'shipping_method',
                'notes'
            }
            missing = required_columns - set(df.columns)
            if missing:
                raise ValueError(f"Отсутствуют обязательные колонки: {missing}")
            all_columns = set(df.columns)
            extra = all_columns - required_columns
            if extra:
                raise ValueError(f"Найдены лишние колонки: {extra}")

            if df.empty:
                raise ValueError("Файл пуст")
            return df

        except Exception:
            raise

    def validate_data_types(self, df):
        errors = []

        for col in ['order_id', 'person_id']:
            if col in df.columns:
                try:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    if df[col].isnull().any():
                        errors.append(f"Колонка '{col}' содержит нецелое число")
                except Exception as e:
                    errors.append(f"Ошибка при проверке колонки '{col}': {e}")

        if 'order_date' in df.columns:
            try:
                df['order_date'] = pd.to_datetime(df['order_date'], format='%Y-%m-%d', errors='coerce')
                if df['order_date'].isnull().any():
                    errors.append("Колонка 'order_date' содержит некорректные даты")
            except Exception as e:
                errors.append(f"Ошибка при проверке колонки 'order_date': {e}")

        if 'total_amount' in df.columns:
            try:
                df['total_amount'] = pd.to_numeric(df['total_amount'], errors='coerce')
                if df['total_amount'].isnull().any():
                    errors.append("Колонка 'total_amount' содержит нечисловые значения")
            except Exception as e:
                errors.append(f"Ошибка при проверке колонки 'total_amount': {e}")

        for col in ['status', 'currency', 'payment_method', 'shipping_method', 'notes']:
            if col in df.columns:
                try:
                    df[col] = df[col].astype(str).replace('nan', '')
                except Exception as e:
                    errors.append(f"Ошибка при приведении колонки к строке: {e}")

        if errors:
            logger.error(f"Ошибки проверки данных в DataFrame: {errors}")
            return False

        return True

    def filter_delivered(self, df):
        delivered = df[df[self.status_column] == self.delivered_status].copy()
        logger.info(f"Доставленных заказов: {len(delivered)} ")
        return delivered

    def calculate_metrics(self, delivered_df):
        delivered_df['total_amount'] = pd.to_numeric(delivered_df['total_amount'], errors='coerce')
        delivered_df = delivered_df.dropna(subset=['total_amount'])
        total_delivered = len(delivered_df)
        total_amount = delivered_df['total_amount'].sum()
        avg_amount = delivered_df['total_amount'].mean() if total_delivered > 0 else 0.0

        return {
            'total_delivered': total_delivered,
            'total_amount': round(total_amount, 2),
            'average_amount': round(avg_amount, 2),
        }

    def process_single_file(self, filepath):
        try:
            df = self.load_file(filepath)
            delivered = self.filter_delivered(df)
            metrics = self.calculate_metrics(delivered)
            return {
                'file': os.path.basename(filepath),
                **metrics,
                'status': 'success'
            }
        except Exception as e:
            logger.error(f"Ошибка при обработке файла {filepath}: {e}")
            return {
                'file': os.path.basename(filepath),
                'total_delivered': 0,
                'total_amount': 0.0,
                'average_amount': 0.0,
                'status': 'error',
                'error_message': str(e)
            }

    def process_all_files(self):
        results = []
        files = [f for f in os.listdir(self.data_dir) if f.endswith('.csv')]
        for filename in files:
            filepath = os.path.join(self.data_dir, filename)
            logger.info(f"Обработка файла: {filename}")
            result = self.process_single_file(filepath)
            results.append(result)
        return results
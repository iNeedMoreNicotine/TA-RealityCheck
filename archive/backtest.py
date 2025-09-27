import sys
from pathlib import Path
print('-'*40)

# 找到專案根目錄 (假設這支程式在 archive/ 裡)
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / 'src'))

from config import DATA_Processed
from pipeline.reality_check import Strategy
import pandas as pd

df = pd.read_csv(DATA_Processed / 'Sim1' / '2330.TW_processed.csv')
paired = Strategy(df)
paired.cross_Open('Close', 'MA_20')
paired.cross_Close('Close', 'MA_20')
paired.calculate_performance()

paired.df = paired.df[['Date', 'Close', 'MA_20', 'Return', 'Position', 'TechReturn']]
print(paired)
print(paired.df)
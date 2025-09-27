import yfinance as yf
import pandas as pd
import os
from pandas_datareader import data
from datetime import datetime

import sys
from pathlib import Path

# 找到專案根目錄，確保能 import src/config
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from config import DATA, DATA_Processed 


def get_stock_data(stockID, start_date, end_date, sim_index, sim3_no = None):
    # get raw data
    yf.pdr_override()

    start_date = datetime.strptime(start_date, '%Y/%m/%d')
    end_date = datetime.strptime(end_date, '%Y/%m/%d')

    df = data.get_data_yahoo([stockID], start_date, end_date)
    df = df.reset_index(drop = False)
    
    # generate tech analysis data
    print('--------------------')
    print('Start generating TA data...')
    # MA
    df['MA_5'] = df['Close'].rolling(5).mean()
    df['MA_20'] = df['Close'].rolling(20).mean()
    df['MA_60'] = df['Close'].rolling(60).mean()
    df['MA_250'] = df['Close'].rolling(250).mean()

    # Max & Min
    df['MAX_5'] = df['Close'].rolling(5).max()
    df['MAX_20'] = df['Close'].rolling(20).max()
    df['MAX_60'] = df['Close'].rolling(60).max()
    df['MAX_250'] = df['Close'].rolling(250).max()

    df['MIN_5'] = df['Close'].rolling(5).min()
    df['MIN_20'] = df['Close'].rolling(20).min()
    df['MIN_60'] = df['Close'].rolling(60).min()
    df['MIN_250'] = df['Close'].rolling(250).min()

    # RSV_9D
    df['MAX_9'] = df['Close'].rolling(9).max()
    df['MIN_9'] = df['Close'].rolling(9).min()
    df['RSV_9'] = 100*(df['Close'] - df['MIN_9'])/(df['MAX_9'] - df['MIN_9'])
    df['RSV_9'] = df['RSV_9'].fillna(0)

    # KD
    for j in range(8, len(df)):
        # initialize KD
        if j == 8:
            df.loc[8, 'K'] = df.loc[8, 'RSV_9']
            df.loc[8, 'D'] = df.loc[8, 'RSV_9']
        else:
            df.loc[j, 'K'] = df.loc[j-1, 'K']*0.67 + df.loc[j, 'RSV_9']*0.33
            df.loc[j, 'D'] = df.loc[j-1, 'D']*0.67 + df.loc[j, 'K']*0.33
    
    # MACD
    # EMA(10) and EMA(26)
    alpha_9 = 2 / (9+1)
    alpha_12 = 2 / (12+1)
    alpha_26 = 2 / (26+1)

    for k in range(len(df)):
        if k == 0:
            df.loc[0, 'EMA_12'] = df.loc[0, 'Close']
            df.loc[0, 'EMA_26'] = df.loc[0, 'Close']
        else:
            df.loc[k, 'EMA_12'] = df.loc[k, 'Close'] * alpha_12 + df.loc[k-1, 'EMA_12'] * (1-alpha_12)
            df.loc[k, 'EMA_26'] = df.loc[k, 'Close'] * alpha_26 + df.loc[k-1, 'EMA_26'] * (1-alpha_26)
        
        df.loc[k, 'DIF'] = df.loc[k, 'EMA_12'] - df.loc[k, 'EMA_26']
    
    for l in range(1, len(df)):
        if l == 1:
            df.loc[1, 'MACD'] = df.loc[1, 'DIF']
        else:
            df.loc[l, 'MACD'] = df.loc[l, 'DIF'] * alpha_9 + df.loc[l-1, 'MACD'] * (1-alpha_9)
    df['DIFMACD'] = df['DIF'] - df['MACD']

    # RSI
    # calculate return
    for n in range(1, len(df)):
        df.loc[n, 'Return'] = (df.loc[n, 'Close'] - df.loc[n-1, 'Close'])/df.loc[n-1, 'Close']
        # calculate RSI
        if n > 14:
            up = []
            down = []
            for b in range(14):
                if df.loc[n-b, 'Return'] > 0:
                    up.append(df.loc[n-b, 'Return'])
                else:
                    down.append(df.loc[n-b, 'Return'])
            RSI = 100*(sum(up)/14)/((sum(up)/14)-(sum(down)/14))
            df.loc[n, 'RSI'] = RSI
    
    df['RSI_MA20'] = df['RSI'].rolling(20).mean()
    df['RSI_MA60'] = df['RSI'].rolling(60).mean()
    df['RSI_MA250'] = df['RSI'].rolling(250).mean()
    
    '''drop NAs'''
    df = df.dropna()
    df = df.reset_index().drop('index', axis = 1)

    '''delete if the date is not in range'''
    df['Date'] = df['Date'].apply(lambda x: x.date())

    if sim_index == 1 or sim_index == 2:
        df = df.loc[df['Date'] >= datetime(2016, 1, 1).date()]

        if not os.path.exists(DATA_Processed / f'Sim{sim_index}'):
            os.makedirs(DATA_Processed / f'Sim{sim_index}')

        file_name = DATA_Processed / f'Sim{sim_index}' / f'{stockID}_processed.csv'
        df.to_csv(file_name, index = False)
        print('Processed file saved.')

    elif sim_index == 3:
        if sim3_no == 1:
            df = df.loc[df['Date'] >= datetime(2016, 1, 1).date()]
        
        elif sim3_no == 2:
            df = df.loc[df['Date'] >= datetime(2018, 1, 1).date()]
        
        elif sim3_no == 3:
            df = df.loc[df['Date'] >= datetime(2020, 1, 1).date()]
    
        if not os.path.exists(DATA_Processed / f'Sim{sim_index}' / f'SubSim{sim3_no}'):
            os.makedirs(DATA_Processed / f'Sim{sim_index}' / f'SubSim{sim3_no}')

        file_name = DATA_Processed / f'Sim{sim_index}' / f'SubSim{sim3_no}' / f'{stockID}_processed.csv'
        df.to_csv(file_name, index = False)
        print('Processed file saved.')

    print(df)

    if df.empty:
        return True
    else:
        return False

'''
period of sim 1 & 2: 2016/1/1 ~ 2020/12/31
period of sim 3: 3 periods
(1) 2016/1/1 ~ 2017/12/31
(3) 2018/1/1 ~ 2019/12/31
(5) 2020/1/1 ~ 2021/12/31
'''

def get_data_by_stockID(sim_index):
    if sim_index == 1:
        '''台灣50'''
        start_date = '2013/1/1'
        end_date = '2020/12/31'

        # drop duplicates in df_id
        df_id = pd.read_excel(DATA / 'All_new.xlsx')
        df_id = df_id.drop_duplicates() 
        df_id = df_id.reset_index().drop('index', axis = 1)

        invalids = []
        for i in range(len(df_id)):
            print('====================')
            print(df_id.loc[i, 'ID'])
            print(f'No. {i+1}')
        
            # get_stock_data(f"{df_id.loc[i, 'ID']}.TW", start_date, end_date, sim_index)
            
            try:
                get_stock_data(f"{df_id.loc[i, 'ID']}.TW", start_date, end_date, sim_index)
            except:
                print('Insufficient data, passing...')
                invalids.append(df_id.loc[i, 'ID'])
                pass

        print('\n')
        print('====================')
        print(f'invalids count: {len(invalids)}')
        print(invalids)


    elif sim_index == 2:
        '''台灣中型100'''
        start_date = '2013/1/1'
        end_date = '2020/12/31'

        # drop duplicates in df_id
        df_id = pd.read_excel(DATA / 'All_中型100.xlsx')
        df_id = df_id.drop_duplicates() 
        df_id = df_id.reset_index().drop('index', axis = 1)

        # drop stocks that are included in sim 1 & sim 3
        df_id_sim1 = pd.read_excel(DATA / 'All_new.xlsx')
        sim1_ID = df_id_sim1['ID'].to_list()
        df_id_new = pd.DataFrame()

        for i in range(len(df_id)):
            if df_id.loc[i, 'ID'] not in sim1_ID:
                df_id_new.loc[i, 'ID'] = df_id.loc[i, 'ID']
        df_id_new = df_id_new.reset_index(drop = True)
        df_id = df_id_new

        invalids = []
        for i in range(len(df_id)):
            print('====================')
            print(int(df_id.loc[i, 'ID']))
            print(f'No. {i+1}')

            try:
                get_stock_data(f"{int(df_id.loc[i, 'ID'])}.TW", start_date, end_date, sim_index)
            except:
                print('Insufficient data, passing...')
                invalids.append(df_id.loc[i, 'ID'])
                pass

        print('\n')
        print('====================')
        print(f'invalids count: {len(invalids)}')
        print(invalids)


    elif sim_index == 3:
        '''模擬一之標的'''
        date_dict = dict()
        date_dict['start_date_1'] = '2013/1/1'
        date_dict['end_date_1'] = '2017/12/31'

        date_dict['start_date_2'] = '2015/1/1'
        date_dict['end_date_2'] = '2019/12/31'

        date_dict['start_date_3'] = '2017/1/1'
        date_dict['end_date_3'] = '2021/12/31'


        # drop duplicates in df_id
        df_id = pd.read_excel(DATA / 'All_new.xlsx')
        df_id = df_id.drop_duplicates() 
        df_id = df_id.reset_index().drop('index', axis = 1)

        for h in range(3):
            invalids = []
            for i in range(len(df_id)):
                print('====================')
                print(df_id.loc[i, 'ID'])
                print(f'No. {i+1}')
            
                # get_stock_data(f"{df_id.loc[i, 'ID']}.TW", start_date, end_date, sim_index)
                
                try:
                    get_stock_data(f"{df_id.loc[i, 'ID']}.TW", date_dict[f'start_date_{h+1}'],  date_dict[f'end_date_{h+1}'], sim_index, h+1)
                except:
                    print('Insufficient data, passing...')
                    invalids.append(df_id.loc[i, 'ID'])
                    pass

            print('\n')
            print('====================')
            print(f'invalids count: {len(invalids)}')
            print(invalids)

    return




get_data_by_stockID(1)
get_data_by_stockID(2)
get_data_by_stockID(3)
import os
import pandas as pd
import numpy as np
from datetime import datetime
from pandas_datareader import data
import yfinance as yf
from pipeline.reality_check import Strategy

import sys
from pathlib import Path

# 找到專案根目錄，確保能 import src/config
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from config import DATA, DATA_Processed, DATA_RawSimResults, DATA_ForMending, RESULTS


def get_stock_data(stockID, start_date, end_date, sim_index, in_out, sim3_no = None):
    # get raw data
    yf.pdr_override()

    start_date = datetime.strptime(start_date, '%Y/%m/%d')
    end_date = datetime.strptime(end_date, '%Y/%m/%d')
    df = data.get_data_yahoo([stockID], start_date, end_date)
    df = df.reset_index()

    # generate tech analysis data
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
    
    # in-sample period
    if in_out == 'in':
        '''delete if the date is not in range'''
        df['Date'] = df['Date'].apply(lambda x: x.date())

        if sim_index == 1 or sim_index == 2:
            df = df.loc[df['Date'] >= datetime(2016, 1, 1).date()]
            file_name = DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim{sim_index}_{stockID}_in.csv'
        
        elif sim_index == 3:
            if sim3_no == 1:
                df = df.loc[df['Date'] >= datetime(2016, 1, 1).date()]

            elif sim3_no == 2:
                df = df.loc[df['Date'] >= datetime(2018, 1, 1).date()]

            elif sim3_no == 3:
                df = df.loc[df['Date'] >= datetime(2020, 1, 1).date()]

            file_name = DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim3_{sim3_no}_{stockID}_in.csv'
        
        df.to_csv(file_name, index = False)
        print('Processed file saved.')

    # out-of sample period
    else:
        '''delete if the date is not in range'''
        df['Date'] = df['Date'].apply(lambda x: x.date())

        if sim_index == 1 or sim_index == 2:
            df = df.loc[df['Date'] >= datetime(2021, 1, 1).date()]
            file_name = DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim{sim_index}_{stockID}_out.csv' 

        elif sim_index == 3:
            if sim3_no == 1:
                df = df.loc[df['Date'] >= datetime(2018, 1, 1).date()]
            
            elif sim3_no == 2:
                df = df.loc[df['Date'] >= datetime(2020, 1, 1).date()]

            elif sim3_no == 3:
                df = df.loc[df['Date'] >= datetime(2022, 1, 1).date()]
            
            file_name = DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim3_{sim3_no}_{stockID}_out.csv'
        
        df.to_csv(file_name, index = False)    
        print('Processed file saved.')
    
    return df

def toString(df, df_path):
    df['每日策略報酬'] = df['每日策略報酬'].apply(lambda x: f'{round(x * 100, 4)} %')
    df['年化策略報酬'] = df['年化策略報酬'].apply(lambda x: f'{round(x * 100, 4)} %')
    df['年化買進持有報酬'] = df['年化買進持有報酬'].apply(lambda x: f'{round(x * 100, 4)} %')

    df.to_csv(df_path, index = False)




'''
period of sim 1 & 2: 2016/1/1 ~ 2020/12/31
period of sim 3: 3 periods
(1) 2016/1/1 ~ 2017/12/31
(2) 2018/1/1 ~ 2019/12/31
(3) 2020/1/1 ~ 2021/12/31
'''

for h in range(2):
    print('='*40)
    sim = pd.read_csv(DATA_ForMending / f'Sim{h+1}.csv')

    sig_10 = 0
    sig_5 = 0
    sig_1 = 0
    sig_10_lst = []
    sig_5_lst = []
    sig_1_lst = []

    for i in range(len(sim)):
        tmp = len(sim.loc[i, 'BestStrat'].split(','))
        StratType = 'cross'
        if tmp != 4:
            StratType = 'filter'
        if sim.loc[i, 'p-value'] <= 0.01:
            sig_1 += 1
            sig_1_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})
        if sim.loc[i, 'p-value'] <= 0.05:
            sig_5 += 1
            sig_5_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})
        if sim.loc[i, 'p-value'] <= 0.1:
            sig_10 += 1
            sig_10_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})

    '''summary of each given sig lvl'''
    # print(f'p-value < 0.1 : {sig_10}')
    # for stock in sig_10_lst:
    #     print(stock)
    # print('-'*40)

    # print(f'p-value < 0.05 : {sig_5}')
    # for stock in sig_5_lst:
    #     print(stock)
    # print('-'*40)

    # print(f'p-value < 0.01 : {sig_1}')
    # for stock in sig_1_lst:
    #     print(stock)
    # print('-'*40)

    # calculate the percentage of sigs
    print(f'num of sigs under 0.1 : {len(sig_10_lst)}')
    print(f'percentage of significants : {round(100*len(sig_10_lst)/len(sim), 2)}%')

    # calculate mean p-value of sigs in each sim 
    # pval_lst = []
    # for stock in sig_10_lst:
    #     pval_lst.append(stock['p-val'])
    # print(f'mean p-val of sigs : {round(np.mean(pval_lst), 4)}')
    
    # calclulate the pecentage of filters
    # tmp = 0
    # pval_lst_cros = []
    # pval_lst_fltr = []
    # for stock in sig_10_lst:
    #     if stock['StratType'] == 'filter':
    #         tmp += 1
    #         pval_lst_fltr.append(stock['p-val'])
    #     else:
    #         pval_lst_cros.append(stock['p-val'])
    
    # print(f'percentage of filter strategies among the sigs: {round(100*tmp/len(sig_10_lst), 2)}%')
    # print()

    result = pd.DataFrame()
    result_out = pd.DataFrame()
    index = 0

    # save the sigs as csv
    # df_sigs = pd.DataFrame(sig_10_lst)
    df_sigs = pd.DataFrame(sig_1_lst)
    df_sigs.to_csv(DATA_ForMending / 'Sigs' / f'SigsInSim{h+1}.csv', index = False)

    # get stock data and calculate return
    start_date_in = '2013/01/01'
    end_date_in = '2020/12/31'

    start_date_out = '2018/01/01'
    end_date_out = '2022/12/31'

    ok = 0
    ng = 0
    
    # backtest
    for stock in sig_1_lst:
        # ID
        ID_tmp = int(stock['ID'])
        ID = f'{ID_tmp}.TW'

        '''get data by stock ID'''
        # get_stock_data(ID, start_date_in, end_date_in, h+1, 'in')
        
        '''calculate return of each sig strat'''
        # read df
        df_in = pd.read_csv(DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim{h+1}_{ID}_in.csv')
        # Strategy
        strat_lst = stock['Strategy'].split(',')
        paired_in = Strategy(df_in)

        # cross
        if len(strat_lst) == 4:
            paired_in.cross_Open(strat_lst[0], strat_lst[1])
            paired_in.cross_Close(strat_lst[2], strat_lst[3])
            paired_in.calculate_performance()
        # filter
        else:
            paired_in.cross_and_filter_Open(strat_lst[0], strat_lst[1], strat_lst[4], strat_lst[5])
            paired_in.cross_and_filter_Close(strat_lst[2], strat_lst[3], strat_lst[6], strat_lst[7])
            paired_in.calculate_performance()
        
        print('='*40)
        print(ID)
        '''summary of in-sample period'''
        # print('In-Sample period')
        # print(paired_in)
        # print("Strategy type: " + stock['StratType'])
        # print(strat_lst)
        # print("p-value: " + str(stock['p-val']))
        # print()

        '''add result to csv'''
        result.loc[index, '股票代號'] = ID
        if stock['StratType'] == 'cross':
            result.loc[index, '策略類型'] = '交叉'
        else:
            result.loc[index, '策略類型'] = '濾網'
        
        result.loc[index, '進場條件'] = f'{strat_lst[0]}, {strat_lst[1]}'
        result.loc[index, '出場條件'] = f'{strat_lst[2]}, {strat_lst[3]}'

        if stock['StratType'] == 'cross':
            result.loc[index, '濾網'] = '-'
        else:
            result.loc[index, '濾網'] = f'{strat_lst[4]}, {strat_lst[5]}'
        
        '''str ver'''
        # result.loc[index, '每日策略報酬'] = f'{round(100 * paired_in.DailyReturn, 2)} %'
        # result.loc[index, '年化策略報酬'] = f'{round(100 * paired_in.TotalReturn, 2)} %'
        # result.loc[index, '年化買進持有報酬'] = f'{round(100 * paired_in.BuyAndHoldReturn, 2)} %'
        # result.loc[index, 'p-value'] = stock['p-val']

        '''float ver'''
        result.loc[index, '每日策略報酬'] = paired_in.DailyReturn
        result.loc[index, '年化策略報酬'] = paired_in.TotalReturn
        result.loc[index, '年化買進持有報酬'] = paired_in.BuyAndHoldReturn
        result.loc[index, 'p-value'] = stock['p-val']

        '''calculate return of each sig strat in out-of-sample period'''
        # get_stock_data(ID, start_date_out, end_date_out, h+1, 'out')
        df_out = pd.read_csv(DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim{h+1}_{ID}_out.csv')
        paired_out = Strategy(df_out)

        # cross
        if len(strat_lst) == 4:
            paired_out.cross_Open(strat_lst[0], strat_lst[1])
            paired_out.cross_Close(strat_lst[2], strat_lst[3])
            paired_out.calculate_performance_tc()
        # filter
        else:
            paired_out.cross_and_filter_Open(strat_lst[0], strat_lst[1], strat_lst[4], strat_lst[5])
            paired_out.cross_and_filter_Close(strat_lst[2], strat_lst[3], strat_lst[6], strat_lst[7])
            paired_out.calculate_performance_tc()
        
        '''summary of out-of-sample period'''
        # print('-'*40)
        # print('Out-of-sample period')
        # print(paired_out)

        result_out.loc[index, '股票代號'] = ID
        if stock['StratType'] == 'cross':
            result_out.loc[index, '策略類型'] = '交叉'
        else:
            result_out.loc[index, '策略類型'] = '濾網'
        
        result_out.loc[index, '進場條件'] = f'{strat_lst[0]}, {strat_lst[1]}'
        result_out.loc[index, '出場條件'] = f'{strat_lst[2]}, {strat_lst[3]}'

        if stock['StratType'] == 'cross':
            result_out.loc[index, '濾網'] = '-'
        else:
            result_out.loc[index, '濾網'] = f'{strat_lst[4]}, {strat_lst[5]}'
        
        '''str ver'''
        # result_out.loc[index, '每日策略報酬'] = f'{round(100 * paired_out.DailyReturn, 2)} %'
        # result_out.loc[index, '年化策略報酬'] = f'{round(100 * paired_out.TotalReturn, 2)} %'
        # result_out.loc[index, '年化買進持有報酬'] = f'{round(100 * paired_out.BuyAndHoldReturn, 2)} %'

        '''float ver'''
        result_out.loc[index, '每日策略報酬'] = paired_out.DailyReturn
        result_out.loc[index, '年化策略報酬'] = paired_out.TotalReturn
        result_out.loc[index, '年化買進持有報酬'] = paired_out.BuyAndHoldReturn

        index += 1
        
        if paired_out.DailyReturn > paired_out.DailyBuyAndHoldReturn:
            ok += 1
        else:
            ng += 1

    # calculate mean
    result.loc[-1, '每日策略報酬'] = np.mean(result['每日策略報酬'])
    result.loc[-1, '年化策略報酬'] = np.mean(result['年化策略報酬'])
    result.loc[-1, '年化買進持有報酬'] = np.mean(result['年化買進持有報酬'])

    result_out.loc[-1, '每日策略報酬'] = np.mean(result_out['每日策略報酬'])
    result_out.loc[-1, '年化策略報酬'] = np.mean(result_out['年化策略報酬'])
    result_out.loc[-1, '年化買進持有報酬'] = np.mean(result_out['年化買進持有報酬'])

    print()
    print('*'*40)
    print(f'Out-of-sample performance of Sim{h+1}')
    print('*'*40)
    print(f'Ok: {ok}')
    print(f'NG: {ng}')
    print()

    result.to_csv(RESULTS / f'Sim{h+1}_Results.csv', index = False, encoding = 'utf-8')
    result_out.to_csv(RESULTS / f'Sim{h+1}_Results_Out.csv', index = False, encoding = 'utf-8')


'''sim 3'''
for h in range(3):
    print('='*40)
    sim = pd.read_csv(DATA_ForMending / f'Sim3_{h+1}.csv')

    sig_10 = 0
    sig_5 = 0
    sig_1 = 0
    sig_10_lst = []
    sig_5_lst = []
    sig_1_lst = []

    for i in range(len(sim)):
        tmp = len(sim.loc[i, 'BestStrat'].split(','))
        StratType = 'cross'
        if tmp != 4:
            StratType = 'filter'
        if sim.loc[i, 'p-value'] <= 0.01:
            sig_1 += 1
            sig_1_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})
        if sim.loc[i, 'p-value'] <= 0.05:
            sig_5 += 1
            sig_5_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})
        if sim.loc[i, 'p-value'] <= 0.1:
            sig_10 += 1
            sig_10_lst.append({'ID': sim.loc[i, 'ID'], 'Strategy': sim.loc[i, 'BestStrat'], 'StratType': StratType, 'p-val': sim.loc[i, 'p-value']})

    '''summary of each given sig lvl'''
    # print(f'p-value < 0.1 : {sig_10}')
    # for stock in sig_10_lst:
    #     print(stock)
    # print('-'*40)

    # print(f'p-value < 0.05 : {sig_5}')
    # for stock in sig_5_lst:
    #     print(stock)
    # print('-'*40)

    # print(f'p-value < 0.01 : {sig_1}')
    # for stock in sig_1_lst:
    #     print(stock)
    # print('-'*40)

    # calculate the percentage of sigs
    print(f'num of sigs under 0.1 : {len(sig_10_lst)}')
    print(f'percentage of significants : {round(100*len(sig_10_lst)/len(sim), 2)}%')

    # calculate mean p-value of sigs in each sim 
    # pval_lst = []
    # for stock in sig_10_lst:
    #     pval_lst.append(stock['p-val'])
    # print(f'mean p-val of sigs : {round(np.mean(pval_lst), 4)}')
    
    # calclulate the pecentage of filters
    # tmp = 0
    # pval_lst_cros = []
    # pval_lst_fltr = []
    # for stock in sig_10_lst:
    #     if stock['StratType'] == 'filter':
    #         tmp += 1
    #         pval_lst_fltr.append(stock['p-val'])
    #     else:
    #         pval_lst_cros.append(stock['p-val'])
    
    # print(f'percentage of filter strategies among the sigs: {round(100*tmp/len(sig_10_lst), 2)}%')
    # print()

    result = pd.DataFrame()
    result_out = pd.DataFrame()
    index = 0

    # save the sigs as csv
    # df_sigs = pd.DataFrame(sig_10_lst)
    df_sigs = pd.DataFrame(sig_1_lst)
    df_sigs.to_csv(DATA_ForMending / 'Sigs' / f'SigsInSim3_{h+1}.csv', index = False)

    # get stock data and calculate return
    if h == 0:
        start_date_in = '2013/01/01'
        end_date_in = '2017/12/31'

        start_date_out = '2015/01/01'
        end_date_out = '2018/12/31'
    
    elif h == 1:
        start_date_in = '2015/01/01'
        end_date_in = '2019/12/31'

        start_date_out = '2017/01/01'
        end_date_out = '2020/12/31'
    
    elif h == 2:
        start_date_in = '2017/01/01'
        end_date_in = '2021/12/31'

        start_date_out = '2019/01/01'
        end_date_out = '2022/12/31'
    
    ok = 0
    ng = 0
    
    # backtest
    for stock in sig_1_lst:
        # ID
        ID_tmp = int(stock['ID'])
        ID = f'{ID_tmp}.TW'

        '''get data by stock ID'''
        # get_stock_data(ID, start_date_in, end_date_in, 3, 'in', h+1)
        
        '''calculate return of each sig strat'''
        # read df
        df_in = pd.read_csv(DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim3_{h+1}_{ID}_in.csv')
        # Strategy
        strat_lst = stock['Strategy'].split(',')
        paired_in = Strategy(df_in)

        # cross
        if len(strat_lst) == 4:
            paired_in.cross_Open(strat_lst[0], strat_lst[1])
            paired_in.cross_Close(strat_lst[2], strat_lst[3])
            paired_in.calculate_performance()
        # filter
        else:
            paired_in.cross_and_filter_Open(strat_lst[0], strat_lst[1], strat_lst[4], strat_lst[5])
            paired_in.cross_and_filter_Close(strat_lst[2], strat_lst[3], strat_lst[6], strat_lst[7])
            paired_in.calculate_performance()
        
        print('='*40)
        print(ID)
        '''summary of in-sample period'''
        # print('In-Sample period')
        # print(paired_in)
        # print("Strategy type: " + stock['StratType'])
        # print(strat_lst)
        # print("p-value: " + str(stock['p-val']))
        # print()

        '''add result to csv'''
        result.loc[index, '股票代號'] = ID
        if stock['StratType'] == 'cross':
            result.loc[index, '策略類型'] = '交叉'
        else:
            result.loc[index, '策略類型'] = '濾網'
        
        result.loc[index, '進場條件'] = f'{strat_lst[0]}, {strat_lst[1]}'
        result.loc[index, '出場條件'] = f'{strat_lst[2]}, {strat_lst[3]}'

        if stock['StratType'] == 'cross':
            result.loc[index, '濾網'] = '-'
        else:
            result.loc[index, '濾網'] = f'{strat_lst[4]}, {strat_lst[5]}'
        
        '''str ver'''
        # result.loc[index, '每日策略報酬'] = f'{round(100 * paired_in.DailyReturn, 2)} %'
        # result.loc[index, '年化策略報酬'] = f'{round(100 * paired_in.TotalReturn, 2)} %'
        # result.loc[index, '年化買進持有報酬'] = f'{round(100 * paired_in.BuyAndHoldReturn, 2)} %'
        # result.loc[index, 'p-value'] = stock['p-val']

        '''float ver'''
        result.loc[index, '每日策略報酬'] = paired_in.DailyReturn
        result.loc[index, '年化策略報酬'] = paired_in.TotalReturn
        result.loc[index, '年化買進持有報酬'] = paired_in.BuyAndHoldReturn
        result.loc[index, 'p-value'] = stock['p-val']

        '''calculate return of each sig strat in out-of-sample period'''
        # get_stock_data(ID, start_date_out, end_date_out, 3, 'out', h+1)
        df_out = pd.read_csv(DATA_ForMending / 'Sigs' / 'DataForSigs' / f'Sim3_{h+1}_{ID}_out.csv')
        paired_out = Strategy(df_out)

        # cross
        if len(strat_lst) == 4:
            paired_out.cross_Open(strat_lst[0], strat_lst[1])
            paired_out.cross_Close(strat_lst[2], strat_lst[3])
            paired_out.calculate_performance_tc()
        # filter
        else:
            paired_out.cross_and_filter_Open(strat_lst[0], strat_lst[1], strat_lst[4], strat_lst[5])
            paired_out.cross_and_filter_Close(strat_lst[2], strat_lst[3], strat_lst[6], strat_lst[7])
            paired_out.calculate_performance_tc()
        
        '''summary of out-of-sample period'''
        # print('-'*40)
        # print('Out-of-sample period')
        # print(paired_out)

        result_out.loc[index, '股票代號'] = ID
        if stock['StratType'] == 'cross':
            result_out.loc[index, '策略類型'] = '交叉'
        else:
            result_out.loc[index, '策略類型'] = '濾網'
        
        result_out.loc[index, '進場條件'] = f'{strat_lst[0]}, {strat_lst[1]}'
        result_out.loc[index, '出場條件'] = f'{strat_lst[2]}, {strat_lst[3]}'

        if stock['StratType'] == 'cross':
            result_out.loc[index, '濾網'] = '-'
        else:
            result_out.loc[index, '濾網'] = f'{strat_lst[4]}, {strat_lst[5]}'
        
        '''str ver'''
        # result_out.loc[index, '每日策略報酬'] = f'{round(100 * paired_out.DailyReturn, 2)} %'
        # result_out.loc[index, '年化策略報酬'] = f'{round(100 * paired_out.TotalReturn, 2)} %'
        # result_out.loc[index, '年化買進持有報酬'] = f'{round(100 * paired_out.BuyAndHoldReturn, 2)} %'

        '''float ver'''
        result_out.loc[index, '每日策略報酬'] = paired_out.DailyReturn
        result_out.loc[index, '年化策略報酬'] = paired_out.TotalReturn
        result_out.loc[index, '年化買進持有報酬'] = paired_out.BuyAndHoldReturn

        index += 1
        
        if paired_out.DailyReturn > paired_out.DailyBuyAndHoldReturn:
            ok += 1
        else:
            ng += 1

    # calculate mean
    result.loc[-1, '每日策略報酬'] = np.mean(result['每日策略報酬'])
    result.loc[-1, '年化策略報酬'] = np.mean(result['年化策略報酬'])
    result.loc[-1, '年化買進持有報酬'] = np.mean(result['年化買進持有報酬'])

    result_out.loc[-1, '每日策略報酬'] = np.mean(result_out['每日策略報酬'])
    result_out.loc[-1, '年化策略報酬'] = np.mean(result_out['年化策略報酬'])
    result_out.loc[-1, '年化買進持有報酬'] = np.mean(result_out['年化買進持有報酬'])

    print()
    print('*'*40)
    print(f'Out-of-sample performance of Sim3_{h+1}')
    print('*'*40)
    print(f'Ok: {ok}')
    print(f'NG: {ng}')
    print()

    result.to_csv(RESULTS / f'Sim3_{h+1}_Results.csv', index = False, encoding = 'utf-8')
    result_out.to_csv(RESULTS/ f'Sim3_{h+1}_Results_Out.csv', index = False, encoding = 'utf-8')

for file_name in os.listdir(RESULTS):
    df = pd.read_csv(f'{RESULTS}/{file_name}')
    toString(df, f'{RESULTS}/{file_name}')
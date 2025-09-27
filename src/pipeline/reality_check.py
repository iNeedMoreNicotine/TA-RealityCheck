import pandas as pd
import numpy as np
from math import log, sqrt
import random
import time
from datetime import datetime
import matplotlib.pyplot as plt
import multiprocessing

import sys
from pathlib import Path

# 找到專案根目錄，確保能 import src/config
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from config import DATA, DATA_Processed, DATA_RawSimResults


class Strategy:
    def __init__(self, df):
        self.df = df
        self.df_pos = None
        self.LongOrder = 0
        self.ShortOrder = 0

        # price of positions when opened
        self.TradesLst_OpenPosition = []
        # price of positions when closed
        self.TradesLst_ClosePosition = []
        self.TradesLst = []

        self.BackTesting_begin = datetime.strptime(self.df.loc[0, 'Date'].split(' ')[0], '%Y-%m-%d')
        self.BackTesting_end = datetime.strptime(self.df.loc[len(self.df)-1, 'Date'].split(' ')[0], '%Y-%m-%d')
        self.TotalDuration = len(df)
        self.BuyAndHoldReturn = 0
        self.DailyBuyAndHoldReturn = 0
        self.DailyReturn = 0

        self.WinRate = 0
        self.TotalReturn = 0

        # attributes regarding the reality check
        self.f_hat_mean = None
        self.V_bar = None
        self.p_value = None

        # string
        self.String = None

    def __str__(self):
        output_str = ''
        output_str += (f'Total Duration : {self.TotalDuration}' + '\n')
        output_str += ('-'*40 + '\n')
        output_str += (f'Buy & Hold Return : {round(self.BuyAndHoldReturn * 100, 4)} %' + '\n')
        output_str += (f'Average Daily Buy & Hold Return : {round(self.DailyBuyAndHoldReturn * 100, 4)} %' + '\n')
        output_str += ('-'*40 + '\n')
        output_str += (f'Total Strategy Return : {round(self.TotalReturn * 100, 4)} %' + '\n')
        output_str += (f'Average Daily Strategy Return : {round(self.DailyReturn * 100, 4)} %' + '\n')
        output_str += (f'Trades made : {len(self.TradesLst)}' + '\n')
        # output_str += (f'Win Rate : {round(self.WinRate, 2)}' + '\n')
        self.String = output_str
        
        return output_str

    def cross_Open(self, indicator_fast, indicator_slow):
        df_backtested = self.df
        # 0 position in the beginning
        df_backtested.loc[0, 'LongPosition'] = 0
        df_backtested.loc[1, 'LongPosition'] = 0

        # 進場條件
        for i in range(1, len(df_backtested)-1):
            if (df_backtested.loc[i, f'{indicator_fast}'] >= df_backtested.loc[i, f'{indicator_slow}']) and (df_backtested.loc[i-1, f'{indicator_fast}'] < df_backtested.loc[i-1, f'{indicator_slow}']):
                df_backtested.loc[i+1, 'LongPosition'] = 1
            else:
                df_backtested.loc[i+1, 'LongPosition'] = 0

        self.df = df_backtested
        return
    
    def cross_Close(self, indicator_fast, indicator_slow):
        df_backtested = self.df
        # 0 position in the beginning
        df_backtested.loc[0, 'ShortPosition'] = 0
        df_backtested.loc[1, 'ShortPosition'] = 0

        # 出場條件
        for i in range(1, len(df_backtested)-1):
            if (df_backtested.loc[i, f'{indicator_fast}'] <= df_backtested.loc[i, f'{indicator_slow}']) and (df_backtested.loc[i-1, f'{indicator_fast}'] > df_backtested.loc[i-1, f'{indicator_slow}']):
                df_backtested.loc[i+1, 'ShortPosition'] = -1
            else:
                df_backtested.loc[i+1, 'ShortPosition'] = 0

        self.df = df_backtested
        return

    def cross_and_filter_Open(self, indicator_fast, indicator_slow, benchmark_filter, indicator_filter):
        df_backtested = self.df
        # 0 position in the beginning
        df_backtested.loc[0, 'LongPosition'] = 0
        df_backtested.loc[1, 'LongPosition'] = 0
        
        # 進場條件
        for i in range(1, len(df_backtested)-1):
            # greater in the normal case of filter (long)
            # equal in some cases of filter (long), like MAX
            if (df_backtested.loc[i, f'{indicator_fast}'] >= df_backtested.loc[i, f'{indicator_slow}']) and (df_backtested.loc[i-1, f'{indicator_fast}'] < df_backtested.loc[i-1, f'{indicator_slow}']) and (df_backtested.loc[i, f'{benchmark_filter}'] >= df_backtested.loc[i, f'{indicator_filter}']):
                df_backtested.loc[i+1, 'LongPosition'] = 1
            else:
                df_backtested.loc[i+1, 'LongPosition'] = 0

        self.df = df_backtested
        return
    
    def cross_and_filter_Close(self, indicator_fast, indicator_slow, benchmark_filter, indicator_filter):
        df_backtested = self.df
        # 0 position in the beginning
        df_backtested.loc[0, 'ShortPosition'] = 0
        df_backtested.loc[1, 'ShortPosition'] = 0
        
        # 出場條件
        for i in range(1, len(df_backtested)-1):
            # greater in the normal case of filter (short)
            # equal in some cases of filter (short), like MIN
            if (df_backtested.loc[i, f'{indicator_fast}'] <= df_backtested.loc[i, f'{indicator_slow}']) and (df_backtested.loc[i-1, f'{indicator_fast}'] > df_backtested.loc[i-1, f'{indicator_slow}']) and (df_backtested.loc[i, f'{benchmark_filter}'] <= df_backtested.loc[i, f'{indicator_filter}']):
                df_backtested.loc[i+1, 'ShortPosition'] = -1
            else:
                df_backtested.loc[i+1, 'ShortPosition'] = 0

        self.df = df_backtested
        return
    
    def integrate_position(self):
        df_integrated = self.df

        IntegratedPosition = []
        for i in range(len(df_integrated)):
            long = df_integrated.loc[i, 'LongPosition']
            short = df_integrated.loc[i, 'ShortPosition']

            if long == 1 and short == 0:
                IntegratedPosition.append(1)
            elif long == 0 and short == -1:
                IntegratedPosition.append(-1)
            else:
                IntegratedPosition.append(0)

        # pair each open and close in IntegratedPosition
        # start with no position and iterate through the list
        # no net short position is allowed, can only short if there's a long position (that is, close)
        PositionLst = [] 
        long_position = False
        for j in range(len(df_integrated)):
            if IntegratedPosition[j] == 1 and long_position == False:
                # After long signal appears, open a new position at the price of open on the next trading day if theres's no exisisting position
                long_position = True
                self.LongOrder += 1
                self.TradesLst_OpenPosition.append({'OpenDate':df_integrated.loc[j, 'Date'], 'OpenPrice':df_integrated.loc[j, 'Open']})

            elif IntegratedPosition[j] == -1 and long_position == True:
                # After short signal appears, close a position at opening price on the next trading day
                long_position = False
                self.ShortOrder += 1
                self.TradesLst_ClosePosition.append({'CloseDate':df_integrated.loc[j, 'Date'], 'ClosePrice':df_integrated.loc[j, 'Open']})
            
            PositionLst.append(long_position)
        df_integrated['Position'] = PositionLst

        # if there's an unclosed position, close on the last day at closing price of available data
        if self.LongOrder != self.ShortOrder:
            self.TradesLst_ClosePosition.append({'CloseDate':df_integrated.loc[len(df_integrated)-1, 'Date'], 'ClosePrice':df_integrated.loc[len(df_integrated)-1, 'Close']})

        for k in range(len(self.TradesLst_OpenPosition)):
            open_date = datetime.strptime(self.TradesLst_OpenPosition[k]['OpenDate'].split(' ')[0], '%Y-%m-%d')
            open_price = self.TradesLst_OpenPosition[k]['OpenPrice']
            close_date = datetime.strptime(self.TradesLst_ClosePosition[k]['CloseDate'].split(' ')[0], '%Y-%m-%d')
            close_price = self.TradesLst_ClosePosition[k]['ClosePrice']

            self.TradesLst.append({'OpenDate':open_date, 'CloseDate':close_date, 'OpenPrice':open_price, 'ClosePrice':close_price})

        for l in range(len(df_integrated)):
            if df_integrated.loc[l, 'Position'] == True:
                df_integrated.loc[l, 'TechReturn'] = df_integrated.loc[l, 'Return']
            else:
                df_integrated.loc[l, 'TechReturn'] = 0
        
        self.df = df_integrated
        self.df_pos = self.df.loc[self.df['Position'].isin([True])].reset_index(drop = False)

        return
 
    def calculate_performance(self):
        self.integrate_position()
        df_calculated = self.df
        
        # calculate the return of each trades
        capital = 1
        gains = 0
        # for each trade, calculate it's return
        for i in range(len(self.TradesLst)):
            open = self.TradesLst[i]['OpenPrice']
            close = self.TradesLst[i]['ClosePrice']
            trade_return = (close - open) / open
            if trade_return > 0:
                gains += 1

            capital = capital * (1 + trade_return)
            self.TradesLst[i]['TradeReturn'] = trade_return

        if len(self.TradesLst) != 0:
            self.WinRate = gains/len(self.TradesLst)
        else:
            self.WinRate = 0

        # calculate buy-and-hold return during the period and convert it into daily return
        self.BuyAndHoldReturn = (df_calculated.loc[len(df_calculated)-1, 'Close'] - df_calculated.loc[0, 'Open'])/df_calculated.loc[0, 'Open']
        self.DailyBuyAndHoldReturn = self.BuyAndHoldReturn / self.TotalDuration
        
        # convert the total return of the strategy and convert it into daily return
        self.TotalReturn = capital - 1
        if self.TotalDuration != 0:
            self.DailyReturn = self.TotalReturn / self.TotalDuration
        else:
            self.DailyReturn = 0

    def calculate_performance_tc(self):
        self.integrate_position()
        df_calculated = self.df
        
        # calculate the return of each trades
        capital = 1
        gains = 0
        # for each trade, calculate it's return
        for i in range(len(self.TradesLst)):
            open = self.TradesLst[i]['OpenPrice'] * 1.001425
            close = self.TradesLst[i]['ClosePrice'] * 0.995575
            trade_return = (close - open) / open
            if trade_return > 0:
                gains += 1

            capital = capital * (1 + trade_return)
            self.TradesLst[i]['TradeReturn'] = trade_return

        if len(self.TradesLst) != 0:
            self.WinRate = gains/len(self.TradesLst)
        else:
            self.WinRate = 0

        # calculate buy-and-hold return during the period and convert it into daily return
        self.BuyAndHoldReturn = (df_calculated.loc[len(df_calculated)-1, 'Close']* 0.99995575 - df_calculated.loc[0, 'Open'] * 1.001425)/df_calculated.loc[0, 'Open'] * 1.001425
        self.DailyBuyAndHoldReturn = self.BuyAndHoldReturn / self.TotalDuration
        
        # convert the total return of the strategy and convert it into daily return
        self.TotalReturn = capital - 1
        if self.TotalDuration != 0:
            self.DailyReturn = self.TotalReturn / self.TotalDuration
        else:
            self.DailyReturn = 0

    # for inference of single model
    def RealityCheck_Return(self, B):
        # the length of indices is equal to the length of df
        indices = list(range(len(self.df)))

        # w.r.t. to 0
        self.df['f_hat'] = self.df['TechReturn']

        # use the mean of detrended return as critical value
        self.f_hat_mean = np.mean(self.df['f_hat'])
        self.V_bar = self.f_hat_mean * sqrt(len(self.df))

        V_starbarLst = []
        for k in range(B):
            # set seed to make sure output is consistent
            random.seed(k)

            # for each bootstrap:
            # generate indicies for resampling
            resample_indices = []
            for _ in range(len(self.df)):
                resample_indices.append(random.choice(indices))

            f_hat_BSLst = []
            for index in resample_indices:
                f_hat_BSLst.append(self.df.loc[index, 'f_hat'])

            f_starbar = np.mean(f_hat_BSLst)
            V_starbar = sqrt(len(self.df))*(f_starbar - self.f_hat_mean)
            V_starbarLst.append(V_starbar)

        counts = 0
        for mean in V_starbarLst:
            if mean > self.V_bar:
                counts += 1
        
        self.p_value = counts/B

# for single stock
def SpecificationSearch_Return(file_path, strategies_cross, strategies_filter, plot = False):
    # file path of .csv
    df = pd.read_csv(file_path)

    print('='*60)
    print('Start processing data...')
    strategy_dict = dict()
    for strategy in strategies_cross:
        paired = Strategy(df)
        paired.cross_Open(strategy[0][0], strategy[0][1])
        paired.cross_Close(strategy[1][0], strategy[1][1])
        paired.calculate_performance()
        
        # w.r.t. 0
        paired.df['f_hat'] = paired.df['TechReturn']

        # use the mean as critical value
        paired.f_hat_mean = np.mean(paired.df['f_hat'])
        paired.V_bar = paired.f_hat_mean * sqrt(len(paired.df))

        # dict of strategies
        strategy_dict[f'{strategy[0][0]},{strategy[0][1]},{strategy[1][0]},{strategy[1][1]}'] = ['cross', paired]

    for strategy in strategies_filter:
        paired = Strategy(df)
        paired.cross_and_filter_Open(strategy[0][0], strategy[0][1], strategy[2][0], strategy[2][1])
        paired.cross_and_filter_Close(strategy[1][0], strategy[1][1], strategy[3][0], strategy[3][1])
        paired.calculate_performance()
        
        # w.r.t. 0
        paired.df['f_hat'] = paired.df['TechReturn']

        # use the mean as critical value 
        paired.f_hat_mean = np.mean(paired.df['f_hat'])
        paired.V_bar = paired.f_hat_mean * sqrt(len(paired.df))

        # dict of strategies
        strategy_dict[f'{strategy[0][0]},{strategy[0][1]},{strategy[1][0]},{strategy[1][1]},{strategy[2][0]},{strategy[2][1]},{strategy[3][0]},{strategy[3][1]}'] = ['filter', paired]
    print('Process completed.')
    print('-'*40)

    # set B
    B = 500
    
    print('Start bootstrapping...')
    # Initial call to print 0% progress
    printProgressBar(0, B, prefix = 'Bootstrap Progress:', suffix = 'Done', length = 50)
    # strategy bootstrapping
    V_barstar_lst = []
    for i in range(B):
        # for each bootstrap:
        # set seed
        random.seed(i)

        # Vbarstar_dict = {(Strategy): Vbarstar, ...}
        Vbarstar_dict = {}
        for key in strategy_dict:
            # for each strategy:
            indices = list(range(len(strategy_dict[key][1].df)))

            # generate indicies for resampling
            resample_indices = []
            for _ in range(len(strategy_dict[key][1].df)):
                resample_indices.append(random.choice(indices))

            f_hat_BSLst = []
            for index in resample_indices:
                f_hat_BSLst.append(strategy_dict[key][1].df.loc[index, 'f_hat'])
            
            # (Strategy): Vbarstar
            f_barstar = np.mean(f_hat_BSLst)
            V_barstar = sqrt(len(strategy_dict[key][1].df)) * (f_barstar - strategy_dict[key][1].f_hat_mean)
            Vbarstar_dict[f'{key}'] = V_barstar

        # set the initial value to negative
        Vbarstar_max = -9999
        # interate through the dictionary and compare the values...
        for key in Vbarstar_dict:
            # Vbarstar
            if Vbarstar_dict[key] > Vbarstar_max:
                Vbarstar_max = Vbarstar_dict[key]
        
        V_barstar_lst.append(Vbarstar_max)

        # Update Progress Bar
        printProgressBar(i+1, B, prefix = 'Bootstrap Progress:', suffix = 'Done', length = 50)

    print('Bootstrapping done, calculating outcome...')
    print('-'*40)

    Vbar_max_str = ''
    Vbar_max = -9999
    # get the maximum V-bar
    for key in strategy_dict:
        Vbar = strategy_dict[key][1].V_bar
        if Vbar > Vbar_max:
            Vbar_max = Vbar
            Vbar_max_str = key
    # best strategy!
    BestStrat = {Vbar_max_str: Vbar_max}
    print('Process completed.')

    # get the maximum V-starbar
    counts = 0
    for Vbarstar in V_barstar_lst:
        if Vbarstar > Vbar_max:
            counts += 1
    p_value = counts/B

    # visualize the reality check
    if plot == True:
        hist = plt.hist(V_barstar_lst, bins = 40, color = 'pink')
        plt.title('Bootstrap Result : Empirical Distribution')
        plt.xlabel('Zero-centered strategy daily returns')
        plt.ylabel('Frequency')
        plt.axvline(Vbar_max, color = 'red', linestyle = 'dashed', linewidth = 1)
        min_ylim, max_ylim = plt.ylim()
        plt.text(Vbar_max*1.5, max_ylim*0.5, f'critical value : {round(Vbar_max, 4)}')
        plt.show()

    # [p_value, BestStrat]
    return [p_value, BestStrat]

# print progress
def printProgressBar(iteration, total, prefix = '', suffix = '', decimals = 1, length = 100, fill = '█', printEnd = "\r"):
    """
    Call in a loop to create terminal progress bar
    @params:
        iteration   - Required  : current iteration (Int)
        total       - Required  : total iterations (Int)
        prefix      - Optional  : prefix string (Str)
        suffix      - Optional  : suffix string (Str)
        decimals    - Optional  : positive number of decimals in percent complete (Int)
        length      - Optional  : character length of bar (Int)
        fill        - Optional  : bar fill character (Str)
        printEnd    - Optional  : end character (e.g. "\r", "\r\n") (Str)
    """
    percent = ("{0:." + str(decimals) + "f}").format(100 * (iteration / float(total)))
    filledLength = int(length * iteration // total)
    bar = fill * filledLength + '-' * (length - filledLength)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end = printEnd)
    # Print New Line on Complete
    if iteration == total: 
        print()

def Bootstrap_MP(path, df_id, index_start, index_end, Paired_Cross, Paired_Filter, num, sim_index, sim3_no = None):
    # 'path' arg is the path of the dir of processed data... 
    df_results = pd.DataFrame()
    errors = []
    for i in range(index_start, index_end):
        stock_i = int(df_id.loc[i, 'ID'])
        print(f'{stock_i}')

        start = time.perf_counter()

        try:
            if sim_index != 3:
                p_value, BestStrat = SpecificationSearch_Return(path + rf'\Sim{sim_index}\{stock_i}.TW_processed.csv', Paired_Cross, Paired_Filter, plot = False)
                df_results.loc[i, 'ID'] = stock_i
                df_results.loc[i, 'p-value'] = p_value
                for key in BestStrat:
                    df_results.loc[i, 'BestStrat'] = key

                '''save file!!!'''
                if sim_index == 1:
                    df_results.to_csv(DATA_RawSimResults / f'Results{num}.csv', index = False)

                elif sim_index == 2:
                    df_results.to_csv(DATA_RawSimResults / f'Results{num}_mid.csv', index = False)

            elif sim_index == 3:
                p_value, BestStrat = SpecificationSearch_Return(path + rf'\Sim3\SubSim{sim3_no}\{stock_i}.TW_processed.csv', Paired_Cross, Paired_Filter, plot = False)
                df_results.loc[i, 'ID'] = stock_i
                df_results.loc[i, 'p-value'] = p_value
                for key in BestStrat:
                    df_results.loc[i, 'BestStrat'] = key

                '''save file!!!'''
                df_results.to_csv(DATA_RawSimResults / f'SubSim{sim3_no}' / f'Sub{sim3_no}Results{num}.csv', index = False)

            print(f'p-value = {p_value}, Best Strategy = {BestStrat}')
            print('\n')

            finish = time.perf_counter()
            print(f'Process finished in {round(finish - start, 2)} second(s).')
            print('\n')

        except:
            finish = time.perf_counter()
            print(f'Process finished in {round(finish - start, 2)} second(s).')
            print('\n')

            errors.append(stock_i)
            continue
    
    df_errors = pd.DataFrame()
    df_errors['errors_ID'] = errors
    if sim_index == 1:
        df_errors.to_csv(DATA_RawSimResults / f'Errors{num}.csv', index = False)
    elif sim_index == 2:
        df_errors.to_csv(DATA_RawSimResults / f'Errors{num}_mid.csv', index = False)
    elif sim_index == 3:
        df_errors.to_csv(DATA_RawSimResults / f'SubSim{sim3_no}' / f'Sub{sim3_no}Errors{num}.csv', index = False)



if __name__ == '__main__':
    '''generate strategy list for reality check'''
    cross_open = [('Close', 'MA_20'), ('Close', 'MA_60'), ('Close', 'MA_250'),
                ('Close', 'MAX_20'), ('Close', 'MAX_60'), ('Close', 'MAX_250'),
                ('MA_20', 'MA_60'), ('MA_20', 'MA_250'), ('MA_60', 'MA_250'),
                ('K', 'D'), ('DIF', 'MACD'),
                ('RSI', 'RSI_MA20'), ('RSI', 'RSI_MA60'), ('RSI', 'RSI_MA250'),
                ('RSI_MA20', 'RSI_MA60'), ('RSI_MA20', 'RSI_MA250'), ('RSI_MA60', 'RSI_MA250'),
                ]

    cross_close = [('Close', 'MA_20'), ('Close', 'MA_60'), ('Close', 'MA_250'),
                ('Close', 'MIN_20'), ('Close', 'MIN_60'),  ('Close', 'MIN_250'),
                ('MA_20', 'MA_60'), ('MA_20', 'MA_250'), ('MA_60', 'MA_250'),
                ('K', 'D'), ('DIF', 'MACD'),
                ('RSI', 'RSI_MA20'), ('RSI', 'RSI_MA60'), ('RSI', 'RSI_MA250'),
                    ('RSI_MA20', 'RSI_MA60'), ('RSI_MA20', 'RSI_MA250'), ('RSI_MA60', 'RSI_MA250'),
                ]

    filters = [
        # Close & MAs
        [('Close', 'MA_20'), ('Close', 'MA_20')],

        # RSI
        [('RSI', 'RSI_MA20'), ('RSI', 'RSI_MA20')]
    ]

    Paired_Cross = []
    Paired_Filter = []
    for open_strat in cross_open:
        for close_strat in cross_close:
            Paired_Cross.append([open_strat, close_strat])

    # 2 filters
    for f in range(2):
        filter_open = filters[f][0]
        filter_close = filters[f][1]
        
        for paired in Paired_Cross:
            if paired[0] != filter_open and paired[1] != filter_close:
                Paired_Filter.append([paired[0], paired[1], filter_open, filter_close])
            else:
                continue

    # for pair in Paired_Cross:
    #     print(pair)
    # print('-'*40)
    # for pair in Paired_Filter:
    #     print(pair)

    path = DATA_Processed

    '''sim 1'''
    df_id_sim1 = pd.read_excel(DATA / 'All_new.xlsx')
    df_id_sim1 = df_id_sim1.drop_duplicates()  
    df_id_sim1 = df_id_sim1.reset_index().drop('index', axis = 1)
    print(f'Sim 1 stock amount: {len(df_id_sim1)}')
    print(df_id_sim1)

    start_1 = 0  # 0 ~ 11
    end_1 = 12
    start_2 = 12  # 12 ~ 23
    end_2 = 24
    start_3 = 24  # 24 ~ 35
    end_3 = 36
    start_4 = 36  # 36 ~ 47
    end_4 = 48
    start_5 = 48  # 48 ~ 59
    end_5 = 60
    start_6 = 60  # 60 ~ 71 
    end_6 = 72
    start_7 = 72  # 72 ~ 83
    end_7 = 84

    manager = multiprocessing.Manager()
    return_dict = manager.dict()
    p1 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_1, end_1, Paired_Cross, Paired_Filter, 1, 1])
    p2 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_2, end_2, Paired_Cross, Paired_Filter, 2, 1])
    p3 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_3, end_3, Paired_Cross, Paired_Filter, 3, 1])
    p4 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_4, end_4, Paired_Cross, Paired_Filter, 4, 1])
    p5 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_5, end_5, Paired_Cross, Paired_Filter, 5, 1])
    p6 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_6, end_6, Paired_Cross, Paired_Filter, 6, 1])
    p7 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim1, start_7, end_7, Paired_Cross, Paired_Filter, 7, 1])

    processes = [p1, p2, p3, p4, p5, p6, p7]
    for process in processes:
        process.start()
    for process in processes:
        process.join()

    print(return_dict.values())


    '''sim 2'''
    # 中型 100
    sim1_id = df_id_sim1['ID'].to_list()
    df_id_sim2 = pd.read_excel(DATA / 'All_中型100.xlsx')
    df_id_sim2_new = pd.DataFrame()

    for h in range(len(df_id_sim2)):
        if df_id_sim2.loc[h, 'ID'] not in sim1_id:
            df_id_sim2_new.loc[h, 'ID'] = df_id_sim2.loc[h, 'ID']
    
    df_id_sim2 = df_id_sim2_new.reset_index(drop = True)
    df_id_sim2 = df_id_sim2.drop_duplicates()  
    df_id_sim2 = df_id_sim2.reset_index().drop('index', axis = 1)
    print(f'Sim 2 stock amount: {len(df_id_sim2)}')
    print(df_id_sim2)

    start_1 = 0  # 0 ~ 8
    end_1 = 9
    start_2 = 9  # 9 ~ 17
    end_2 = 18
    start_3 = 18  # 18 ~ 26
    end_3 = 27
    start_4 = 27  # 27 ~ 35
    end_4 = 36
    start_5 = 36  # 36 ~ 44
    end_5 = 45
    start_6 = 45  # 45 ~ 53
    end_6 = 54
    start_7 = 54  # 54 ~ 62
    end_7 = 63
    start_8 = 63  # 63 ~ 71
    end_8 = 72

    manager = multiprocessing.Manager()
    return_dict = manager.dict()
    p1 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_1, end_1, Paired_Cross, Paired_Filter, 1, 2])
    p2 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_2, end_2, Paired_Cross, Paired_Filter, 2, 2])
    p3 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_3, end_3, Paired_Cross, Paired_Filter, 3, 2])
    p4 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_4, end_4, Paired_Cross, Paired_Filter, 4, 2])
    p5 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_5, end_5, Paired_Cross, Paired_Filter, 5, 2])
    p6 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_6, end_6, Paired_Cross, Paired_Filter, 6, 2])
    p7 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_7, end_7, Paired_Cross, Paired_Filter, 7, 2])
    p8 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim2, start_8, end_8, Paired_Cross, Paired_Filter, 8, 2])

    processes = [p1, p2, p3, p4, p5, p6, p7, p8]
    for process in processes:
        process.start()
    for process in processes:
        process.join()

    print(return_dict.values())


    '''sim 3'''
    df_id_sim3 = pd.read_excel(DATA / 'All_new.xlsx')
    df_id_sim3 = df_id_sim3.drop_duplicates()  
    df_id_sim3 = df_id_sim3.reset_index().drop('index', axis = 1)
    print(f'Sim 3 stock amount: {len(df_id_sim3)}')
    print(df_id_sim3)

    start_1 = 0  # 0 ~ 11
    end_1 = 12
    start_2 = 12  # 12 ~ 23
    end_2 = 24
    start_3 = 24  # 24 ~ 35
    end_3 = 36
    start_4 = 36  # 36 ~ 47
    end_4 = 48
    start_5 = 48  # 48 ~ 59
    end_5 = 60
    start_6 = 60  # 60 ~ 71 
    end_6 = 72
    start_7 = 72  # 72 ~ 83
    end_7 = 84

    for i in range(3):
        manager = multiprocessing.Manager()
        return_dict = manager.dict()
        p1 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_1, end_1, Paired_Cross, Paired_Filter, 1, 3, i+1])
        p2 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_2, end_2, Paired_Cross, Paired_Filter, 2, 3, i+1])
        p3 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_3, end_3, Paired_Cross, Paired_Filter, 3, 3, i+1])
        p4 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_4, end_4, Paired_Cross, Paired_Filter, 4, 3, i+1])
        p5 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_5, end_5, Paired_Cross, Paired_Filter, 5, 3, i+1])
        p6 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_6, end_6, Paired_Cross, Paired_Filter, 6, 3, i+1])
        p7 = multiprocessing.Process(target = Bootstrap_MP, args = [path, df_id_sim3, start_7, end_7, Paired_Cross, Paired_Filter, 7, 3, i+1])

        processes = [p1, p2, p3, p4, p5, p6, p7]
        for process in processes:
            process.start()
        for process in processes:
            process.join()

        print(return_dict.values())
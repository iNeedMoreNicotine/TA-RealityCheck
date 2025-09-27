import pandas as pd

import sys
from pathlib import Path

# 找到專案根目錄，確保能 import src/config
ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "src"))
from config import DATA, DATA_Processed, DATA_RawSimResults, DATA_ForMending


'''concat and mend'''
'''sim 1'''
df_id_1 = pd.read_excel(DATA / 'All_new.xlsx')
df_id_1 = df_id_1.drop_duplicates()  
df_id_1 = df_id_1.reset_index().drop('index', axis = 1)
df_id_1.to_csv(DATA_ForMending / 'DataForSim1.csv', index = False)

df_integrated = pd.DataFrame()
for i in range(7):
    df_tmp = pd.read_csv(DATA_RawSimResults / f'Results{i+1}.csv')
    df_integrated = pd.concat([df_integrated, df_tmp])
# df_integrated = df_integrated.drop_duplicates()
df_integrated = df_integrated.reset_index().drop('index', axis = 1)
df_integrated.to_csv(DATA_ForMending / 'Sim1.csv', index = False)

print('-'*40)
print('Sim 1')
print(f'length of original data: {len(df_id_1)}')
print(f'length of sim: {len(df_integrated)}')

ok = True
for j in range(len(df_id_1['ID'])):
    if df_id_1.loc[j, 'ID'] in df_integrated['ID'].to_list():
        pass
    else:
        ok = False
        print(df_id_1.loc[j, 'ID'])
print(f'ok: {ok}')


'''sim 2'''
df_id_2 = pd.read_excel(DATA / 'All_中型100.xlsx')
df_id_2 = df_id_2.drop_duplicates()  
df_id_2 = df_id_2.reset_index().drop('index', axis = 1)

sim1_ID = df_id_1['ID'].to_list()
df_id_2_new = pd.DataFrame()
for i in range(len(df_id_2)):
    if df_id_2.loc[i, 'ID'] not in sim1_ID:
        df_id_2_new.loc[i, 'ID'] = df_id_2.loc[i, 'ID']
df_id_2_new = df_id_2_new.reset_index(drop = True)
df_id_2 = df_id_2_new
df_id_2.to_csv(DATA_ForMending / 'DataForSim2.csv', index = False)

df_integrated = pd.DataFrame()
for i in range(8):
    df_tmp = pd.read_csv(DATA_RawSimResults / f'Results{i+1}_mid.csv')
    df_integrated = pd.concat([df_integrated, df_tmp])
# df_integrated = df_integrated.drop_duplicates()
df_integrated = df_integrated.reset_index().drop('index', axis = 1)
df_integrated.to_csv(DATA_ForMending / 'Sim2.csv', index = False)

print('-'*40)
print('Sim 2')
print(f'length of original data: {len(df_id_2)}')
print(f'length of sim: {len(df_integrated)}')

ok = True
for j in range(len(df_id_2['ID'])):
    if df_id_2.loc[j, 'ID'] in df_integrated['ID'].to_list():
        pass
    else:
        ok = False
        print(int(df_id_2.loc[j, 'ID']))
print(f'ok: {ok}')


'''sim 3'''
df_id_3 = pd.read_csv(DATA_ForMending / 'DataForSim1.csv')

for h in range(3):
    df_integrated = pd.DataFrame()
    for i in range(7):
        df_tmp = pd.read_csv(DATA_RawSimResults / f'SubSim{h+1}' / f'Sub{h+1}Results{i+1}.csv')
        df_integrated = pd.concat([df_integrated, df_tmp])
    # df_integrated = df_integrated.drop_duplicates()
    df_integrated = df_integrated.reset_index().drop('index', axis = 1)
    df_integrated.to_csv(DATA_ForMending / f'Sim3_{h+1}.csv', index = False)

    print('-'*40)
    print(f'Sim 3 - {h+1}')
    print(f'length of original data: {len(df_id_3)}')
    print(f'length of sim: {len(df_integrated)}')

    ok = True
    for j in range(len(df_id_3['ID'])):
        if df_id_3.loc[j, 'ID'] in df_integrated['ID'].to_list():
            pass
        else:
            ok = False
            print(df_id_3.loc[j, 'ID'])
    print(f'ok: {ok}')
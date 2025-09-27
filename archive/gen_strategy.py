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

    # Close & MAXs X Close & MINs
    # [('Close', 'MAX_20'), ('Close', 'MIN_20')],

    # RSI
    [('RSI', 'RSI_MA20'), ('RSI', 'RSI_MA20')]
]

Paired_Cross = []
Paired_Filter = []
for open_strat in cross_open:
    for close_strat in cross_close:
        Paired_Cross.append([open_strat, close_strat])

# 3 filters
for f in range(2):
    filter_open = filters[f][0]
    filter_close = filters[f][1]
    
    for paired in Paired_Cross:
        if paired[0] != filter_open and paired[1] != filter_close:
            Paired_Filter.append([paired[0], paired[1], filter_open, filter_close])
        else:
            continue

# for checking codes
for pair in Paired_Cross:
    print(pair)
print('-'*40)
for pair in Paired_Filter:
    print(pair)

print(len(Paired_Cross))
print(len(Paired_Filter))
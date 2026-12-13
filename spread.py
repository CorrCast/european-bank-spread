"""European bank spread study. Python 3.10+."""
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def inputs(path):
    if not path:
        rng = np.random.default_rng(600)
        dates = pd.bdate_range('2019-01-03',periods=1258)
        moves = rng.multivariate_normal([.0001,.0002],[[.0003,.00014],[.00014,.00032]],len(dates))
        prices = pd.DataFrame(100*np.exp(moves.cumsum(axis=0)),index=dates,columns=['EXV1','KBE'])
        prices.iloc[45::62,0] = np.nan
        return prices,None
    if path.lower().endswith('.csv'):
        return pd.read_csv(path,parse_dates=['Date'],index_col='Date')[['EXV1','KBE']],None
    raw = pd.read_excel(path,sheet_name='DATA',engine='openpyxl')
    def series(i):
        data = raw.iloc[:,[i,i+4]].dropna()
        return pd.Series(data.iloc[:,1].values,index=pd.DatetimeIndex(data.iloc[:,0]))
    eu,us = series(0),series(8)
    cached = pd.read_excel(path,sheet_name='Analysis',index_col=0,usecols='A:I',engine='openpyxl')
    return pd.DataFrame({'EXV1':eu.reindex(us.index),'KBE':us}),cached


def replay(prices):
    if len(prices)<9 or not prices.index.is_monotonic_increasing or prices.index.has_duplicates:
        raise ValueError('Use at least nine distinct dates in increasing order')
    p = prices.astype(float).ffill()
    if prices.KBE.isna().any() or not np.isfinite(p.values).all() or p.min().min()<=0:
        raise ValueError('Supply positive closes and mark missing European closes with blanks')
    ret = p.pct_change(fill_method=None)
    # The first two European windows contain four and five numeric returns.
    spread = (ret.EXV1.rolling(6,min_periods=4).mean()-ret.KBE.rolling(3).mean()).shift()
    o = pd.DataFrame(index=p.index[5:])
    o.index.name = 'Date'
    o['EU open'] = prices.EXV1.notna().loc[o.index]
    o['Spread'] = spread.loc[o.index]
    o['Median'] = o.Spread.rolling(3,min_periods=1).median()
    o['Signal'] = np.where(o.Spread>o.Median,-1,1)
    o['Held'] = o.Signal.shift(1,fill_value=0)
    # Allow a position change at a European close only when that quote exists.
    o['Constrained'] = o.Signal.where(o['EU open']).ffill().shift(1).fillna(0)
    o['Passive'] = ret.EXV1.loc[o.index]
    o.iloc[0,o.columns.get_loc('Passive')] = 0
    o['Gross'] = o.Held*o.Passive
    o['Calendar'] = o.Constrained*o.Passive
    o['Turnover'] = o.Constrained.diff().abs().fillna(0)
    for bp in [5,10,20]:
        o[f'{bp} bp'] = o.Calendar-o.Turnover*bp/10000
    for key in ['Gross','Passive','Calendar','5 bp','10 bp','20 bp']:
        level = 100*(1+o[key]).cumprod()
        o[key+' index'] = level
        o[key+' DD'] = level/level.cummax()-1
    return o


def analyze(prices,cached):
    o = replay(prices)
    if cached is not None:
        assert cached.index.equals(prices.index)
        for j,key in [(4,'Spread'),(5,'Signal'),(6,'Gross'),(7,'Gross index')]:
            start = int(key=='Gross')
            np.testing.assert_allclose(o[key].iloc[start:],cached.iloc[5+start:,j],rtol=0,atol=1e-8)
    changed = prices.copy()
    changed.iloc[-1,:] *= 1.2
    assert replay(changed).Signal.equals(o.Signal)
    assert o.Signal.iloc[:-1].tolist()==o.Held.iloc[1:].tolist()
    names = ['Gross','Passive','Calendar','5 bp','10 bp','20 bp']
    annual = (1+o[names]).groupby(o.index.year).prod()-1
    stats = pd.DataFrame(index=names)
    stats['Final index'] = [o[k+' index'].iloc[-1] for k in names]
    stats['Return'] = stats['Final index']/100-1
    stats['CAGR'] = (stats['Final index']/100)**(365.25/(o.index[-1]-o.index[0]).days)-1
    stats['Max DD'] = [o[k+' DD'].min() for k in names]
    stats['Ann vol'] = o[names].iloc[1:].std()*np.sqrt(252)
    return o,annual,stats


def export(o,annual,stats,label):
    navy,teal,orange = '#173552','#00796F','#BD5529'
    fig,axes = plt.subplots(2,2,figsize=(14,8))
    fig.subplots_adjust(top=.80,left=.07,right=.96,bottom=.13,wspace=.23,hspace=.53)
    fig.text(.06,.92,'European banks   /   Cross-market signal',fontsize=24,color=navy,weight='bold')
    fig.text(.06,.86,f'{label}    •    {o.index[0]:%d %b %Y} – {o.index[-1]:%d %b %Y}    •    ETF PRICE RETURNS',color=teal,weight='bold')
    a,b,c,d = axes.flat
    for ax,title in zip(axes.flat,['Growth of 100','Drawdown from peak (%)','Calendar-year returns (%)','European close constraint  /  ending index']):
        ax.set_title(title,loc='left',color=navy,weight='bold',pad=10)
        ax.spines[:].set_visible(False)
        ax.grid(axis='y',alpha=.2)
        ax.tick_params(length=0,labelsize=9)
    for key,color in [('Passive',navy),('Gross',teal),('10 bp',orange)]:
        a.plot(o.index,o[key+' index'],label=key,color=color,lw=1.5)
        b.plot(o.index,100*o[key+' DD'],color=color,lw=1.3)
    a.legend(frameon=False,fontsize=9)
    x=np.arange(len(annual))
    for offset,key,color in [(-.18,'Passive',navy),(.18,'Gross',teal)]:
        c.bar(x+offset,annual[key]*100,width=.34,color=color)
    c.set_xticks(x,annual.index)
    vals = stats.loc[['Calendar','5 bp','10 bp','20 bp'],'Final index']
    bars=d.bar(['0 bp','5 bp','10 bp','20 bp'],vals,color=[teal,orange,orange,orange],width=.58)
    d.bar_label(bars,fmt='%.1f',padding=3)
    d.set_ylim(0,max(vals)*1.18)
    fig.text(.06,.038,'Gross replicates Excel. Passive holds EXV1. Costs apply per one-way unit traded. First and last years may be partial.',color=navy)
    fig.savefig('bank_spread.png',dpi=150)
    plt.close(fig)
    with pd.ExcelWriter('Bank_Spread_Review.xlsx',engine='xlsxwriter',datetime_format='yyyy-mm-dd') as writer:
        for name,frame in [('Summary',stats),('Annual',annual),('Daily',o)]:
            frame.to_excel(writer,sheet_name=name)
            sheet=writer.sheets[name]
            sheet.freeze_panes(1,1)
            sheet.set_column(0,0,16)
            for j,col in enumerate(frame.columns,1):
                fmt='#,##0.00' if col.endswith('index') or col in ['Held','Signal','Turnover','Constrained'] else '0.00%'
                sheet.set_column(j,j,17,writer.book.add_format({'num_format':fmt}))
            if name=='Summary':
                sheet.write('A9',label)
                sheet.write('A10','Calendar holds through missing European closes. Cost cases apply to Calendar. Gross and Passive exclude costs.')
                sheet.insert_image('A12','bank_spread.png',{'x_scale':.50,'y_scale':.50})
    stats.to_csv('summary.csv')
    o.to_csv('daily.csv')


if __name__=='__main__':
    path = sys.argv[1] if len(sys.argv)>1 else None
    o,annual,stats = analyze(*inputs(path))
    print(stats,annual,sep='\n')
    print(o.index[[0,-1]],len(o),o.Held.value_counts(),(~o['EU open']).sum(),(o.Held!=o.Constrained).sum(),o.Turnover.sum())
    export(o,annual,stats,'LOCAL DATA' if path else 'SYNTHETIC DEMO')

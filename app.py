import os, re, time
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
import requests

app = Flask(__name__)
S = requests.Session()
S.headers.update({'User-Agent': os.getenv('SEC_USER_AGENT', 'PersonalResearchTerminal contact@example.com'), 'Accept-Encoding':'gzip, deflate'})
FINNHUB = 'https://finnhub.io/api/v1'
CACHE = {}

def cached(key, ttl, fn):
    now = time.time()
    if key in CACHE and now-CACHE[key][0] < ttl: return CACHE[key][1]
    value = fn(); CACHE[key] = (now,value); return value

def symbol(value):
    value = value.strip().upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,14}', value): raise ValueError('Invalid symbol')
    return value

def finnhub(path, **params):
    key = os.getenv('FINNHUB_API_KEY')
    if not key: raise ValueError('Set FINNHUB_API_KEY in your environment to enable market data')
    r = S.get(FINNHUB+path, params={**params,'token':key}, timeout=12)
    r.raise_for_status(); data=r.json()
    if isinstance(data,dict) and data.get('error'): raise ValueError(data['error'])
    return data

@app.errorhandler(Exception)
def error(e):
    if isinstance(e, HTTPException):
        return jsonify(error=e.description or e.name), e.code
    return jsonify(error=str(e)), 400 if isinstance(e,ValueError) else 502

@app.get('/')
def home(): return render_template('index.html')

@app.get('/api/market/<kind>/<ticker>')
def market(kind,ticker):
    t=symbol(ticker)
    if kind=='quote': return jsonify(cached((kind,t),15,lambda:finnhub('/quote',symbol=t)))
    if kind=='profile': return jsonify(cached((kind,t),86400,lambda:finnhub('/stock/profile2',symbol=t)))
    if kind=='news': return jsonify(cached((kind,t),300,lambda:finnhub('/company-news',symbol=t,**{'from':__import__('datetime').date.fromordinal(__import__('datetime').date.today().toordinal()-7).isoformat(),'to':__import__('datetime').date.today().isoformat()})))
    if kind=='candles':
        # Stooq daily history is delayed; no paid candle entitlement required.
        from io import StringIO
        import csv
        def load():
            r=S.get('https://stooq.com/q/d/l/',params={'s':t.lower()+'.us','i':'d'},timeout=15); r.raise_for_status()
            text=r.text or ''
            first=(text.lstrip().splitlines() or [''])[0]
            if text.lstrip().startswith('<') or 'Date' not in first:
                low=text.lower()
                if 'verify your browser' in low or 'enable javascript' in low:
                    raise ValueError('Stooq returned a browser-check page instead of price history; the daily chart is unavailable from this environment')
                raise ValueError('No Stooq daily history for this symbol')
            rows=list(csv.DictReader(StringIO(text)))
            if not rows or 'Date' not in rows[0]: raise ValueError('No Stooq daily history for this symbol')
            return [{'date':row['Date'],'close':float(row['Close'])} for row in rows[-365:]]
        return jsonify(cached((kind,t),3600,load))
    raise ValueError('Unknown market endpoint')

def sec_cik(t):
    def load():
        r=S.get('https://www.sec.gov/files/company_tickers.json',timeout=15);r.raise_for_status()
        return {v['ticker'].upper(): str(v['cik_str']).zfill(10) for v in r.json().values()}
    tickers=cached('sec_tickers',86400,load)
    return tickers.get(t) or tickers.get(t.replace('.','-')) or tickers.get(t.replace('-','.'))

@app.get('/api/filings/<ticker>')
def filings(ticker):
    t=symbol(ticker)
    def load():
        cik=sec_cik(t)
        if not cik: raise ValueError('Ticker not found in SEC company list')
        r=S.get(f'https://data.sec.gov/submissions/CIK{cik}.json',timeout=15);r.raise_for_status()
        recent=r.json()['filings']['recent']; out=[]
        for i,form in enumerate(recent['form']):
            if form not in ('10-K','10-Q','8-K'): continue
            accession=recent['accessionNumber'][i].replace('-','')
            out.append({'form':form,'date':recent['filingDate'][i], 'url':f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{recent['primaryDocument'][i]}"})
            if len(out)>=20:break
        return out
    return jsonify(cached(('filings',t),3600,load))

if __name__=='__main__': app.run(host='127.0.0.1',port=int(os.getenv('PORT','5000')),debug=False)

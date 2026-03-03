# A股复盘后端 API
# 基于 Flask + AKShare

from flask import Flask, jsonify, request
from flask_cors import CORS
import akshare as ak
import pandas as pd
import json

app = Flask(__name__)
CORS(app)

# 错误处理
def safe_response(data, error_msg="数据获取失败"):
    """安全返回数据或错误信息"""
    try:
        if data is None or (isinstance(data, (pd.DataFrame, pd.Series)) and data.empty):
            return jsonify({"error": error_msg}), 500
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/index', methods=['GET'])
def get_index():
    """获取大盘指数"""
    try:
        # 获取上证指数、深证成指、创业板指
        df = ak.stock_zh_index_spot()

        # 过滤出三大指数
        indices = df[df['代码'].isin(['000001', '399001', '399006'])]

        result = {}
        for _, row in indices.iterrows():
            code = row['代码']
            result[code] = {
                'name': row['名称'],
                'current': float(row['最新价']) if pd.notna(row['最新价']) else 0,
                'change': float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                'volume': float(row['成交量']) if pd.notna(row['成交量']) else 0,
            }

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/market', methods=['GET'])
def get_market_stats():
    """获取市场涨跌统计数据"""
    try:
        # 获取涨跌停数量
        df_limit_up = ak.stock_zh_a_limit_up_spot()
        df_limit_down = ak.stock_zh_a_limit_down_spot()

        # 获取涨跌家数
        df = ak.stock_zh_index_spot()

        # 简单统计
        total_stocks = len(df)
        advancers = len(df[df['涨跌幅'] > 0])
        decliners = len(df[df['涨跌幅'] < 0])

        return jsonify({
            'advancers': int(advancers),
            'decliners': int(decliners),
            'limitUps': int(len(df_limit_up)) if df_limit_up is not None else 0,
            'limitDowns': int(len(df_limit_down)) if df_limit_down is not None else 0,
            'total': int(total_stocks)
        })
    except Exception as e:
        return jsonify({
            'advancers': 0,
            'decliners': 0,
            'limitUps': 0,
            'limitDowns': 0,
            'error': str(e)
        }), 200

@app.route('/api/sector', methods=['GET'])
def get_sector():
    """获取板块排行"""
    try:
        df = ak.stock_board_industry_name_em()

        # 按涨跌幅排序，取前15
        df_sorted = df.sort_values('涨跌幅', ascending=False).head(15)

        result = []
        for _, row in df_sorted.iterrows():
            result.append({
                'code': row['板块代码'],
                'name': row['板块名称'],
                'change': float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                'volume': float(row['总市值']) if pd.notna(row['总市值']) else 0,
                'inflow': float(row['净流入额']) if '净流入额' in row and pd.notna(row.get('净流入额')) else 0,
            })

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/limitup', methods=['GET'])
def get_limitup():
    """获取涨停股列表"""
    try:
        df = ak.stock_zh_a_limit_up_spot()

        if df is None or df.empty:
            return jsonify([])

        # 取前20只
        df_limited = df.head(20)

        result = []
        for _, row in df_limited.iterrows():
            result.append({
                'code': row['代码'],
                'name': row['名称'],
                'price': float(row['最新价']) if pd.notna(row['最新价']) else 0,
                'change': float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0,
                'reason': row.get('所属行业', '热门') if pd.notna(row.get('所属行业')) else '热门',
            })

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/kline', methods=['GET'])
def get_kline():
    """获取K线数据"""
    code = request.args.get('code', 'sh000001')

    try:
        # 转换为AKShare需要的格式
        symbol = f"{code.replace('sh', '')}" if 'sh' in code else f"{code.replace('sz', '')}"

        df = ak.stock_zh_index_daily(symbol=symbol)

        if df is None or df.empty:
            return jsonify([])

        # 取最近60天数据
        df_limited = df.tail(60)

        result = []
        for _, row in df_limited.iterrows():
            result.append({
                'date': str(row['date']),
                'open': float(row['open']) if pd.notna(row['open']) else 0,
                'close': float(row['close']) if pd.notna(row['close']) else 0,
                'high': float(row['high']) if pd.notna(row['high']) else 0,
                'low': float(row['low']) if pd.notna(row['low']) else 0,
                'volume': float(row['volume']) if pd.notna(row['volume']) else 0,
            })

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/northbound', methods=['GET'])
def get_northbound():
    """获取北向资金流向"""
    try:
        df = ak.stock_hsgt_nfhgd_detail(start_date='20240101', end_date='20300101')

        if df is None or df.empty:
            # 返回模拟数据
            return jsonify([
                {'time': '09:30', 'inflow': 0},
                {'time': '10:00', 'inflow': 0},
                {'time': '10:30', 'inflow': 0},
                {'time': '11:00', 'inflow': 0},
                {'time': '11:30', 'inflow': 0},
                {'time': '13:00', 'inflow': 0},
                {'time': '13:30', 'inflow': 0},
                {'time': '14:00', 'inflow': 0},
                {'time': '14:30', 'inflow': 0},
                {'time': '15:00', 'inflow': 0},
            ])

        # 取最近10条数据
        df_limited = df.tail(10)

        result = []
        for i, (_, row) in enumerate(df_limited.iterrows()):
            result.append({
                'time': f"{9 + i//2}:{30 if i%2==0 else 0}",
                'inflow': float(row.get('北向净流入', 0)) if pd.notna(row.get('北向净流入')) else 0,
            })

        return jsonify(result)
    except Exception as e:
        # 返回空数据
        return jsonify([
            {'time': '09:30', 'inflow': 0},
            {'time': '10:00', 'inflow': 0},
            {'time': '10:30', 'inflow': 0},
            {'time': '11:00', 'inflow': 0},
            {'time': '11:30', 'inflow': 0},
            {'time': '13:00', 'inflow': 0},
            {'time': '13:30', 'inflow': 0},
            {'time': '14:00', 'inflow': 0},
            {'time': '14:30', 'inflow': 0},
            {'time': '15:00', 'inflow': 0},
        ])

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

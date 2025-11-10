#!/usr/bin/env python3
import os
import random
import datetime
from elasticsearch import Elasticsearch, helpers
from dotenv import load_dotenv

# ==========================
# .env 読み込み
# ==========================
load_dotenv()

ES_ENDPOINT = os.getenv("ES_ENDPOINT")
ES_API_KEY = os.getenv("ES_API_KEY")
INDEX_METRICS = os.getenv("ES_INDEX_METRICS", "metrics")
INDEX_INVENTORY = os.getenv("ES_INDEX_INVENTORY", "inventory")

if not ES_ENDPOINT or not ES_API_KEY:
    raise ValueError("❌ ES_ENDPOINT または ES_API_KEY が .env に設定されていません")

# ==========================
# Elasticsearch クライアント
# ==========================
es = Elasticsearch(
    ES_ENDPOINT,
    api_key=ES_API_KEY,
    request_timeout=30
)

# ==========================
# サンプルデータ定義
# ==========================
regions = ["ap-northeast-1", "us-east-1", "eu-central-1"]
hosts = [
    {"name": "web-01", "arch": "x86_64"},
    {"name": "api-02", "arch": "arm64"},
    {"name": "db-03", "arch": "x86_64"},
]
providers = ["aws", "gcp"]

def generate_metrics(num=30):
    """metrics インデックス用データ"""
    for _ in range(num):
        host = random.choice(hosts)
        region = random.choice(regions)
        provider = random.choice(providers)
        yield {
            "_index": INDEX_METRICS,
            "_source": {
                "@timestamp": datetime.datetime.utcnow().isoformat() + "Z",
                "host": {"name": host["name"], "architecture": host["arch"]},
                "cloud": {"provider": provider, "region": region},
                "metricset": {"name": "system"},
                "system": {
                    "cpu": {"usage": round(random.uniform(0.1, 0.95), 2)},
                    "memory": {"used_pct": round(random.uniform(0.2, 0.95), 2)}
                }
            }
        }

def generate_inventory():
    """inventory インデックス用データ"""
    models = ["Dell R740", "Dell R640", "HP ProLiant DL380", "GCP e2-highmem-4"]
    for host in hosts:
        for region in regions:
            provider = random.choice(providers)
            yield {
                "_index": INDEX_INVENTORY,
                "_source": {
                    "host": {"name": host["name"]},
                    "cloud": {"provider": provider, "region": region},
                    "hardware": {
                        "model": random.choice(models),
                        "rack": f"rack-{random.randint(1, 20)}",
                        "serial_number": f"SN{random.randint(100000,999999)}"
                    }
                }
            }

# ==========================
# インデックス作成
# ==========================
# metricsインデックス再作成
def recreate_metrics_index():
    if es.indices.exists(index=INDEX_METRICS):
        print(f"⚠️ {INDEX_METRICS} 存在するため削除")
        es.indices.delete(index=INDEX_METRICS)
    print(f"✅ {INDEX_METRICS} を作成")
    es.indices.create(index=INDEX_METRICS)

# inventoryインデックス作成（LOOKUP JOIN用）
def create_inventory_index_lookup():
    if es.indices.exists(index=INDEX_INVENTORY):
        print(f"⚠️ {INDEX_INVENTORY} 存在するため削除")
        es.indices.delete(index=INDEX_INVENTORY)
    print(f"✅ {INDEX_INVENTORY} を index.mode=lookup で作成")
    es.indices.create(
        index=INDEX_INVENTORY,
        body={
            "settings": {
                "index": {
                    "mode": "lookup"
                }
            }
        }
    )


# ==========================
# データ投入
# ==========================
def push_data():
    print("🚀 データ投入中...")
    helpers.bulk(es, generate_metrics(30))
    helpers.bulk(es, generate_inventory())
    print(f"✅ データ投入完了: [{INDEX_METRICS}], [{INDEX_INVENTORY}]")

# ==========================
# 実行
# ==========================
if __name__ == "__main__":
    try:
        info = es.info()
        print(f"✅ Elasticsearch 接続成功: cluster={info['cluster_name']}, version={info['version']['number']}")

        # インデックス作成
        recreate_metrics_index()
        create_inventory_index_lookup()

        # データ投入
        push_data()
    except Exception as e:
        print(f"❌ エラー: {e}")

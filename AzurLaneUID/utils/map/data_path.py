from pathlib import Path

# 数据文件路径定义，参照 BlueArchiveUID 的 make_map.py 格式
MAP = Path(__file__).parent
DATA = MAP / "data"

ship_map_path = DATA / "ship_map.json"
equipment_map_path = DATA / "equipment_map.json"
augment_map_path = DATA / "augment_map.json"
stage_map_path = DATA / "stage_map.json"

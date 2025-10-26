import json
import glob

# file = "experts_data/101_to_500_connections.json"

# with open(file, "r", encoding="utf-8") as f:
#     data = json.load(f)

# experts = data[-1]

# with open(f"{file}_fixed.json", "w", encoding="utf-8") as f:
#     json.dump(experts, f, indent=2)

# print(f"cleaned {len(experts)} entries")


# def calculate_total_and_merge():
#     files = glob.glob("experts_data/*fixed.json")
#     files.append("experts_data/0_to_100_connections.json")

#     total = 0
#     merged = []
#     for file in files:
#         with open(file, "r") as f:
#             data = json.load(f)
#         total += len(data)

#         merged.extend(data)

#         print(f"{file} entries: {len(data)}")

#     with open("Complete_Main_Page.json", "w", encoding="utf-8") as f:
#         json.dump(merged, f, indent=2)

#     print("Total data: ", len(merged))


# calculate_total_and_merge()

# import json, csv
import json
import csv
import glob


# input_json = "Complete_Main_Page.json"
# OUTPU = "marketing_experts.csv"

# fields = [
#     "first_name",
#     "last",
#     "full_name",
#     "title",
#     "company",
#     "image_url",
#     "skills",
#     "profile_url",
#     "followers_range",
# ]

# with open(input_json, "r", encoding="utf-8") as f:
#     data = json.load(f)

# with open(OUTPU, "w", encoding="utf-8") as csvfile:
#     writer = csv.DictWriter(csvfile, fieldnames=fields)
#     writer.writeheader()
#     for expert in data:
#         expert["skills"] = ", ".join(expert.get("skills", []))
#         writer.writerow({k: expert.get(k, "") for k in fields})

# print(f"✅ CSV exported successfully: {OUTPU}")


def dedupe_experts(data):
    """
    Deduplicate expert data based on multiple criteria.
    Removes duplicates based on profile_url, email, or name+company combination.
    """
    seen = set()
    deduped = []
    duplicates_removed = 0

    for expert in data:
        # Create unique identifiers for deduplication
        full_name = expert.get("full_name", "").strip().lower()

        unique_key = full_name

        if unique_key not in seen:
            seen.add(unique_key)
            deduped.append(expert)
        else:
            duplicates_removed += 1
            print(
                f"Removed duplicate: {expert.get('full_name', 'Unknown')} - {expert.get('company', 'Unknown')}"
            )

    print(f"✅ Deduplication complete: {duplicates_removed} duplicates removed")
    print(f"✅ Unique experts remaining: {len(deduped)}")

    return deduped


def load_and_dedupe_json_files(file_pattern="experts_data/*.json"):
    """
    Load multiple JSON files, combine them, and deduplicate.
    """
    import glob
    import json

    all_experts = []

    # Load all JSON files matching the pattern
    for file_path in glob.glob(file_pattern):
        print(f"Loading: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_experts.extend(data)
                elif isinstance(data, dict):
                    for key, value in data.items():
                        if isinstance(value, list):
                            all_experts.extend(value)
                print(
                    f"  Loaded {len(data) if isinstance(data, list) else sum(len(v) for v in data.values() if isinstance(v, list))} experts"
                )
        except Exception as e:
            print(f"Error loading {file_path}: {e}")

    print(f"Total experts before deduplication: {len(all_experts)}")

    # Deduplicate
    deduped_experts = dedupe_experts(all_experts)

    return deduped_experts


def export_to_csv(data, output_file="marketing_experts.csv"):
    """
    Export expert data to CSV format.
    """
    import csv

    fields = [
        "first_name",
        "last",
        "full_name",
        "title",
        "company",
        "image_url",
        "skills",
        "profile_url",
        "followers_range",
    ]

    with open(output_file, "w", encoding="utf-8", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields)
        writer.writeheader()

        for expert in data:
            if isinstance(expert.get("skills"), list):
                expert["skills"] = ", ".join(expert.get("skills", []))

            writer.writerow({k: expert.get(k, "") for k in fields})

    print(f"✅ CSV exported successfully: {output_file}")


if __name__ == "__main__":
    input_json = "Complete_Main_Page.json"

    print(f"Loading data from: {input_json}")

    try:
        with open(input_json, "r", encoding="utf-8") as f:
            data = json.load(f)

        print(f"Loaded {len(data)} experts from {input_json}")

        experts = dedupe_experts(data)

        export_to_csv(experts, "marketing_experts_deduped.csv")

        with open("Complete_Main_Page_deduped.json", "w", encoding="utf-8") as f:
            json.dump(experts, f, indent=2, ensure_ascii=False)

        print(f"✅ Deduped JSON saved: Complete_Main_Page_deduped.json")

    except FileNotFoundError:
        print(f"❌ Error: {input_json} not found!")
    except Exception as e:
        print(f"❌ Error loading {input_json}: {e}")

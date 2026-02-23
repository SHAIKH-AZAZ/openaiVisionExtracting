import os
import json
from tqdm import tqdm

from config import INPUT_DIR, OUTPUT_DIR
from pdf_to_images import convert_pdf_to_images
from vision_extractor import extract_from_image


# ===============================
# LOAD PROMPT
# ===============================

def load_prompt():
    with open(os.path.join(os.path.dirname(__file__), "prompt_3.txt"), "r") as f:
        return f.read()


# ===============================
# COLUMN EXPANSION (FIXED)
# ===============================

def expand_columns(text):
    """
    Converts:
    AC1,2,11 AC48,49
    →
    AC1,AC2,AC11,AC48,AC49

    Handles already prefixed values correctly.
    """

    if not text:
        return None

    text = text.replace("\n", " ").replace(" ", "")

    result = []
    tokens = text.split(",")

    current_prefix = ""

    for token in tokens:
        if not token:
            continue

        # If token starts with letters → new prefix
        if token[0].isalpha():
            prefix = ''.join([c for c in token if c.isalpha()])
            number = ''.join([c for c in token if c.isdigit()])
            current_prefix = prefix

            if number:
                result.append(f"{prefix}{number}")

        else:
            # Token is only number
            if current_prefix and token.isdigit():
                result.append(f"{current_prefix}{token}")

    return ",".join(result)


# ===============================
# PROCESS PDF
# ===============================

def process_pdf(pdf_path):

    file_name = os.path.splitext(os.path.basename(pdf_path))[0]
    file_output_folder = os.path.join(OUTPUT_DIR, file_name)
    os.makedirs(file_output_folder, exist_ok=True)

    print(f"\n📄 Converting {file_name}.pdf to images...")
    image_paths = convert_pdf_to_images(pdf_path, file_output_folder)

    prompt = load_prompt()
    final_footings = []
    footing_counter = 1

    for img_path in tqdm(image_paths):

        result = extract_from_image(img_path, prompt)

        try:
            parsed = json.loads(result)
        except:
            print("⚠ JSON parse failed")
            print(result)
            continue

        for footing in parsed.get("footings", []):

            dia = sorted(list(set(footing.get("reinforcement", {}).get("dia", []))))
            spacing = sorted(list(set(footing.get("reinforcement", {}).get("spacing", []))))

            raw_text = footing.get("column_id", "")
            raw_text = raw_text.replace("\n", " ")

            ac_part = ""
            bc_part = ""

            segments = raw_text.split()

            for seg in segments:
                if seg.startswith("AC"):
                    ac_part += seg + ","
                elif seg.startswith("BC"):
                    bc_part += seg + ","

            ac_columns = expand_columns(ac_part.strip(","))
            bc_columns = expand_columns(bc_part.strip(","))

            # 🔥 SAME footing_id for AC & BC
            if ac_columns:
                final_footings.append({
                    "footing_id": str(footing_counter),
                    "column_id": ac_columns,
                    "size": footing.get("size"),
                    "reinforcement": {
                        "dia": dia,
                        "spacing": spacing
                    },
                    "nos": footing.get("nos"),
                    "mix": footing.get("mix"),
                    "steel_grade": footing.get("steel_grade")
                })

            if bc_columns:
                final_footings.append({
                    "footing_id": str(footing_counter),
                    "column_id": bc_columns,
                    "size": footing.get("size"),
                    "reinforcement": {
                        "dia": dia,
                        "spacing": spacing
                    },
                    "nos": footing.get("nos"),
                    "mix": footing.get("mix"),
                    "steel_grade": footing.get("steel_grade")
                })

            # 🔥 increment ONLY ONCE per footing block
            footing_counter += 1

    output_data = {"footings": final_footings}

    output_file = os.path.join(file_output_folder, f"{file_name}.json")

    with open(output_file, "w") as f:
        json.dump(output_data, f, indent=2)

    print(f"✅ Output saved to {output_file}")


# ===============================
# MAIN
# ===============================

def main():

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    pdf_files = [
        f for f in os.listdir(INPUT_DIR)
        if f.lower().endswith(".pdf")
    ]

    if not pdf_files:
        print("⚠ No PDF files found in input folder.")
        return

    for pdf in pdf_files:
        process_pdf(os.path.join(INPUT_DIR, pdf))


if __name__ == "__main__":
    main()

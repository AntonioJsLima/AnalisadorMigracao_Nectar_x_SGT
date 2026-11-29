sgt_path = r"c:\Users\antonioneto.est\Downloads\Dados- De.Para\atendimentos.csv"

with open(sgt_path, "r", encoding="utf-8", errors="ignore") as f:
    header = f.readline()
    h_cols = [c.strip() for c in header.split(";")]

    # Procura atendimento 847118 (LUPAIN FOODS - 1161227/2026)
    for line in f:
        if "847118" in line:
            parts = line.split(";")
            print("=== LINHA DO ATENDIMENTO 847118 (LUPAIN FOODS) ===")
            for idx, (h, p) in enumerate(zip(h_cols, parts)):
                if p.strip() != "":
                    print(f"[{idx}] {h} ---> '{p}'")
            break

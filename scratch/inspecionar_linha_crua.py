sgt_path = r"c:\Users\antonioneto.est\Downloads\Dados- De.Para\atendimentos.csv"

with open(sgt_path, "r", encoding="utf-8", errors="ignore") as f:
    header = f.readline()
    print("=== HEADER DO CSV ===")
    print(header)
    print("\nTotal de colunas no header:", len(header.split(";")))

    # Procura linha do atendimento 807431
    for i in range(20000):
        line = f.readline()
        if not line:
            break
        if "807431" in line:
            print("\n=== LINHA CRUA DO ATENDIMENTO 807431 ===")
            print(line)
            parts = line.split(";")
            print(f"Total de campos na linha: {len(parts)}")
            h_cols = [c.strip() for c in header.split(";")]
            for idx, (h, p) in enumerate(zip(h_cols, parts)):
                print(f"[{idx}] {h} ---> '{p}'")
            if len(parts) > len(h_cols):
                print(f"CAMPOS EXTRAS: {parts[len(h_cols):]}")
            break

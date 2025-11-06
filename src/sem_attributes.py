def definirGramaticaAtributos():
    md = """
# Fase 3 — Gramática de Atributos (resumo)

## Tipos usados
- `int`, `real`, `bool`, `unit`

## Regras principais
- `BINOP(+, -, *) : num × num -> num` (promoção para `real` se algum operando for `real`).
- `BINOP(|) : num × num -> real`.
- `BINOP(/) : int × int -> int`; `BINOP(%) : int × int -> int`.
- `BINOP(^) : num × int -> num`.
- `RELOP : num × num -> bool`.
- `MEMSTORE : (valor:num, MEM) -> unit`.
- `MEMLOAD : (MEM) -> num` (erro se não inicializada).
- `RES(EXPR) -> unit`; `RESCMD (N RES) -> unit`.

## Estruturas de controle
- `IF(COND:bool, BLOCK, BLOCK) -> unit`
- `WHILE(COND:bool, BLOCK) -> unit`
""".strip()
    return {"markdown": md}

import os, sys, json, argparse
from .api_wrappers import lerTokens, lerTokensDeArquivoJSON, parsear, gerarArvore
from .sem_analyzer import SemAnalyzer
from .sem_attributes import definirGramaticaAtributos

def main():
    p = argparse.ArgumentParser(description="Fase 3 – Analisador Semântico (RPN)")
    p.add_argument("input", help="arquivo .txt OU 'dummy' para usar --input-tokens")
    p.add_argument("-o","--output", default="out/ast_atribuida.json", help="arquivo de saída JSON")
    p.add_argument("--input-tokens", help="JSON com vetor de tokens (modo dummy)")
    args = p.parse_args()

    os.makedirs("out", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    if args.input.lower() == "dummy":
        if not args.input_tokens:
            print("Erro: em modo 'dummy' use --input-tokens <arquivo.json>", file=sys.stderr); sys.exit(2)
        tokens = lerTokensDeArquivoJSON(args.input_tokens)
        fonte = f"[TOKENS JSON: {args.input_tokens}]"
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
        tokens = lerTokens(text)
        fonte = args.input

    ast = parsear(tokens)

    with open(os.path.join("docs","arvore_ultima_execucao.md"),"w",encoding="utf-8") as f:
        f.write("# Árvore sintática (última execução)\n\n```\n")
        f.write(json.dumps(gerarArvore(ast), ensure_ascii=False, indent=2))
        f.write("\n```\n")

    sem = SemAnalyzer()
    _, atrib_fallback = sem.analyze(ast)
    try:
        atribuida = sem.to_attributed_dict(ast)
    except Exception:
        atribuida = atrib_fallback

    with open(os.path.join("docs","arvore_atribuida.md"),"w",encoding="utf-8") as f:
        f.write("# Árvore atribuída (última execução)\n\nFonte: "+fonte+"\n\n```\n")
        f.write(json.dumps(atribuida, ensure_ascii=False, indent=2))
        f.write("\n```\n")

    ga = definirGramaticaAtributos()
    with open(os.path.join("docs","gramatica_atributos.md"),"w",encoding="utf-8") as f:
        f.write(ga.get("markdown",""))

    with open(os.path.join("docs","julgamento_de_tipos.md"),"w",encoding="utf-8") as f:
        f.write("# Julgamento de tipos\n\n```\n")
        f.write("\n".join(sem.type_judgement))
        f.write("\n```\n")

    if sem.errors:
        with open(os.path.join("docs","erros_semanticos.md"),"w",encoding="utf-8") as f:
            f.write("# Erros semânticos (última execução)\n\n")
            for e in sem.errors:
                linha = e.line if getattr(e, "line", None) else "?"
                f.write(f"- ERRO SEMÂNTICO [Linha {linha}]: {e.msg}\n")
                if getattr(e, "context",""):
                    f.write(f"  - Contexto: {e.context}\n")
    else:
        err_md = os.path.join("docs","erros_semanticos.md")
        if os.path.exists(err_md): os.remove(err_md)

    with open(args.output,"w",encoding="utf-8") as f:
        json.dump(atribuida, f, ensure_ascii=False, indent=2)

    print("[OK] AST atribuída salva em:", args.output)
    print("[OK] Documentos gerados em docs/")

if __name__ == "__main__":
    main()

// Gabriel Fischer Domakoski  
// Nome do grupo no Canvas: [RA3 7]

# Fase 3 – Analisador Semântico + Atribuição de Tipos (RPN)

Este projeto implementa a **Fase 3** do compilador, adicionando **atribuição de tipos**, checagens semânticas e geração de uma **AST anotada com atributos**, sobre o analisador sintático LL(1) desenvolvido na Fase 2.

A linguagem segue a notação **RPN (Reverse Polish Notation)** estendida com estruturas de controle.

---

##  Funcionalidades desta fase

- Lê código RPN e gera AST
- Atribui tipos (int, real, mem)
- Verifica consistência semântica
  - tipos incompatíveis
  - atribuições inválidas
  - memória usada sem valor
- Gera documentação automática:
  - `docs/gramatica_atributos.md`
  - `docs/julgamento_de_tipos.md`
  - `docs/arvore_atribuida.md`

---

##  Estrutura do projeto

```
/src
  tokens.py
  lexer_io.py
  token_io.py
  ast_nodes.py
  parser_ll1.py
  sem_attributes.py
  sem_analyzer.py
  api_wrappers.py
  errors.py
  main.py

/tests
  teste1.txt
  teste2.txt
  teste3.txt
  tokens1.json

/docs
  gramatica_ebnf.md
  gramatica_atributos.md 
  julgamento_de_tipos.md 
  arvore_ultima_execucao.md
  arvore_atribuida.md

/out
  ast_atribuida.json
```

---

##  Execução

### **Modo Source** (entrada `.txt`)
```
python -m src.main tests/teste1.txt -o out/ast_atribuida.json
python -m src.main tests/teste2.txt -o out/ast_atribuida.json
python -m src.main tests/teste3.txt -o out/ast_atribuida.json
```

### **Modo Tokens** (entrada `.json`)
```
python -m src.main dummy --input-tokens tests/tokens1.json -o out/ast_atribuida.json
```

---

##  Saída

- `out/ast_atribuida.json`: AST com atributos de tipo
- `docs/` arquivos de documentação semântica

---

##  Exemplos de erros detectados

| Tipo de erro | Exemplo |
|--------------|--------|
Uso de memória sem valor | `(X)` sem atribuição antes  
Operações inválidas | `(3 "abc" +)`  
Tipos incompatíveis | `(3.14 2 +)` → espera coerção ou erro  
Parênteses faltando | `((2 3 +)`  

---

from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from .ast_nodes import ASTNode

@dataclass
class SemError(Exception):
    msg: str
    line: Optional[int] = None
    context: str = ""

class SemAnalyzer:
    def __init__(self):
        self.mem_table: Dict[str, str] = {}
        self.inferred_types: Dict[int, str] = {}
        self.errors: List[SemError] = []
        self.type_judgement: List[str] = []

    def log(self, msg: str):
        self.type_judgement.append(msg)


    def set_type(self, node: ASTNode, t: str):
        self.inferred_types[id(node)] = t

    def get_type(self, node: ASTNode):
        return self.inferred_types.get(id(node))

    def err(self, msg: str, node: Optional[ASTNode]=None, context: str=""):
        e = SemError(msg=msg, line=getattr(node, "line", None), context=context)
        self.errors.append(e)
        self.type_judgement.append(f"ERRO: {msg} (linha {e.line or '?'})")

    def analyze(self, ast: ASTNode):
        root_type = self.visit(ast)
        return {"type": root_type, "errors": len(self.errors)}, self.to_attributed_dict(ast)

    def to_attributed_dict(self, node: ASTNode) -> Dict[str, Any]:
        return {
            "kind": node.kind,
            "value": node.value,
            "type": self.get_type(node),
            "children": [self.to_attributed_dict(c) for c in node.children]
        }

    
    def visit(self, node: ASTNode) -> str:
        k = node.kind

        if k == "PROGRAM":
            for c in node.children:
                self.visit(c)
            self.set_type(node, "unit")
            self.log("[PROGRAM] ⇒ unit")
            return "unit"

        if k == "BLOCK":
            for st in node.children:
                self.visit(st)
            self.set_type(node, "unit")
            self.log("[BLOCK] ⇒ unit")
            return "unit"

        if k == "NUM":
            t = "real" if ('.' in str(node.value)) else "int"
            self.set_type(node, t)
            self.log(f"[NUM] {node.value} : {t}")
            return t

        if k == "MEM":
            self.set_type(node, "mem")
            self.log(f"[MEM ident] {node.value} : mem")
            return "mem"

        if k == "MEMSTORE":
            val_t = self.visit(node.children[0])
            m = node.children[1]
            if val_t not in ("int","real"):
                self.err("Atribuição exige tipo numérico (int/real)", node)
                val_t = "int"
            self.mem_table[m.value] = val_t
            self.set_type(node, "unit")
            self.log(f"[MEMSTORE] {m.value} := {val_t} ⇒ unit")
            return "unit"

        if k == "MEMLOAD":
            m = node.children[0]
            if m.value not in self.mem_table:
                self.err(f"MEM '{m.value}' não inicializada", node)
                t = "int"
            else:
                t = self.mem_table[m.value]
            self.set_type(node, t)
            self.log(f"[MEMLOAD] {m.value} : {t}")
            return t

        if k == "BINOP":
            a = self.visit(node.children[0])
            b = self.visit(node.children[1])
            out_t = self.type_binop(node.value, a, b, node)
            self.log(f"[BINOP '{node.value}'] lhs:{a} rhs:{b} ⇒ {out_t}")
            return out_t

        if k == "RELOP":
            a = self.visit(node.children[0])
            b = self.visit(node.children[1])
            if a not in ("int","real") or b not in ("int","real"):
                self.err("Relop exige operandos numéricos", node)
            self.set_type(node, "bool")
            self.log(f"[RELOP '{node.value}'] lhs:{a} rhs:{b} ⇒ bool")
            return "bool"

        if k == "IF":
            cond_t = self.visit(node.children[0])
            if cond_t != "bool":
                self.err("Condição do IF deve ser booleana", node)
            self.visit(node.children[1])
            self.visit(node.children[2])
            self.set_type(node, "unit")
            self.log("[IF] cond:bool ⇒ unit")
            return "unit"

        if k == "WHILE":
            cond_t = self.visit(node.children[0])
            if cond_t != "bool":
                self.err("Condição do WHILE deve ser booleana", node)
            self.visit(node.children[1])
            self.set_type(node, "unit")
            self.log("[WHILE] cond:bool ⇒ unit")
            return "unit"

        if k == "RES":
            t = self.visit(node.children[0])
            self.set_type(node, "unit")
            self.log(f"[RES] expr:{t} ⇒ unit")
            return "unit"

        if k == "RESCMD":
            if node.children:
                tchild = self.visit(node.children[0])
                self.log(f"[RESCMD arg] {tchild}")
            self.set_type(node, "unit")
            self.log("[RESCMD] (N RES) ⇒ unit")
            return "unit"

        for c in node.children:
            self.visit(c)
        self.set_type(node, "unit")
        self.log(f"[{k}] ⇒ unit")
        return "unit"

    def promote(self, a: str, b: str) -> str:
        return "real" if ("real" in (a, b)) else "int"

    def type_binop(self, op: str, a: str, b: str, node: ASTNode) -> str:
        if op in {"+","-","*"}:
            if a not in ("int","real") or b not in ("int","real"):
                self.err(f"Operação {op} exige numéricos", node)
            t = self.promote(a,b); self.set_type(node, t); return t
        if op == "|":
            if a not in ("int","real") or b not in ("int","real"):
                self.err("Divisão real exige numéricos", node)
            self.set_type(node, "real"); return "real"
        if op == "/":
            if a != "int" or b != "int":
                self.err("Divisão inteira exige int/int", node)
            self.set_type(node, "int"); return "int"
        if op == "%":
            if a != "int" or b != "int":
                self.err("Resto exige int/int", node)
            self.set_type(node, "int"); return "int"
        if op == "^":
            if b != "int":
                self.err("Expoente deve ser int", node)
            self.set_type(node, "real" if a=="real" else "int"); return "real" if a=="real" else "int"
        self.err(f"Operador desconhecido: {op}", node)
        self.set_type(node, "int"); return "int"

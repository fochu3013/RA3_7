from typing import List
from .tokens import Token, TokenType
from .errors import ParseError
from . import ast_nodes as AST


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.i = 0  # índice do token atual

    # ===== utilidades de navegação =====
    def peek(self, k: int = 0) -> Token:
        j = self.i + k
        if j >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[j]

    def advance(self) -> Token:
        t = self.peek()
        if self.i < len(self.tokens):
            self.i += 1
        return t

    def match(self, ttype: TokenType) -> bool:
        if self.peek().type == ttype:
            self.advance()
            return True
        return False

    def expect(self, ttype: TokenType, msg: str) -> Token:
        t = self.peek()
        if t.type != ttype:
            raise ParseError(msg, t.line, t.col)
        return self.advance()

    def save(self) -> int:
        return self.i

    def restore(self, pos: int) -> None:
        self.i = pos

    # ===== gramática de alto nível =====
    # PROGRAM -> LIST EOF
    def parse_program(self) -> AST.ASTNode:
        lst = self.parse_list()
        self.expect(TokenType.EOF, "EOF esperado ao final do programa")
        return AST.program(lst)

    # LIST -> (vazio) | STMT LIST
    def parse_list(self) -> AST.ASTNode:
        stmts: List[AST.ASTNode] = []
        # Lista aceita vários STMT em sequência até encontrar RPAREN/EOF/etc.
        while True:
            t = self.peek()
            # Heurística de parada para listas:
            if t.type in (TokenType.RPAREN, TokenType.EOF):
                break
            # tenta um STMT; se falhar, sai
            pos = self.save()
            try:
                stmts.append(self.parse_stmt())
            except ParseError:
                self.restore(pos)
                break
        return AST.block(stmts)

    # STMT -> EXPR | IF_STMT | WHILE_STMT  (com backtracking leve)
    def parse_stmt(self) -> AST.ASTNode:
        pos = self.save()
        try:
            return self.parse_expr()
        except ParseError:
            self.restore(pos)

        pos = self.save()
        try:
            return self.parse_ifstmt()
        except ParseError:
            self.restore(pos)

        pos = self.save()
        try:
            return self.parse_whilestmt()
        except ParseError:
            self.restore(pos)

        t = self.peek()
        raise ParseError("Declaração inválida; esperado EXPR/IF/WHILE", t.line, t.col)

    # ===== EXPRESSÕES RPN =====
    # EXPR formas suportadas:
    #   NUM
    #   ( NUM RES )             -> RESCMD
    #   ( NUM MEM )             -> MEMSTORE
    #   ( MEM )                 -> MEMLOAD
    #   ( EXPR EXPR OP )        -> BINOP
    #   ( EXPR RES )            -> RES (print)
    #
    # Observação: COND e estruturas de controle NÃO são EXPR; são parseadas à parte.
    def parse_expr(self) -> AST.ASTNode:
        la = self.peek().type

        # NUM isolado
        if la == TokenType.NUM:
            return AST.num(self.advance().lexeme)

        # MEM isolado não é permitido como EXPR (deve ser (MEM) ou (V MEM))
        if la == TokenType.MEM:
            t = self.peek()
            raise ParseError("MEM deve ser usado como (MEM) ou (V MEM)", t.line, t.col)

        # Formas entre parênteses
        if la == TokenType.LPAREN:
            self.advance()

            # ( NUM RES )    -> RESCMD
            save = self.save()
            try:
                n = self.expect(TokenType.NUM, "Número esperado em (N RES)")
                self.expect(TokenType.RES, "RES esperado em (N RES)")
                self.expect(TokenType.RPAREN, "')' esperado")
                return AST.rescmd(AST.num(n.lexeme))
            except ParseError:
                self.restore(save)

            # ( NUM MEM )    -> MEMSTORE
            save = self.save()
            try:
                v = self.expect(TokenType.NUM, "Número esperado em (V MEM)")
                m = self.expect(TokenType.MEM, "MEM esperado (maiúsculas)")
                self.expect(TokenType.RPAREN, "')' esperado")
                return AST.memstore(AST.num(v.lexeme), AST.mem(m.lexeme))
            except ParseError:
                self.restore(save)

            # ( MEM )        -> MEMLOAD
            save = self.save()
            try:
                m = self.expect(TokenType.MEM, "MEM esperado em (MEM)")
                self.expect(TokenType.RPAREN, "')' esperado")
                return AST.memload(AST.mem(m.lexeme))
            except ParseError:
                self.restore(save)

            # ( EXPR EXPR OP )
            save = self.save()
            try:
                e1 = self.parse_expr()
                e2 = self.parse_expr()
                op = self.expect(TokenType.OP, "Operador aritmético esperado (+ - * | / % ^)")
                self.expect(TokenType.RPAREN, "')' esperado")
                return AST.binop(op.lexeme, e1, e2)
            except ParseError:
                self.restore(save)

            # ( EXPR RES )
            save = self.save()
            try:
                e = self.parse_expr()
                self.expect(TokenType.RES, "RES esperado ao final de '( EXPR RES )'")
                self.expect(TokenType.RPAREN, "')' esperado")
                return AST.res(e)
            except ParseError:
                self.restore(save)

            t = self.peek()
            raise ParseError("Forma de expressão inválida após '('", t.line, t.col)

        t = self.peek()
        raise ParseError(f"Expressão inválida: '{t.lexeme}'", t.line, t.col)

    # ===== COND / BLOCK / IF / WHILE =====
    # COND -> '(' EXPR EXPR RELOP ')'
    def parse_cond(self) -> AST.ASTNode:
        self.expect(TokenType.LPAREN, "'(' esperado em COND")
        e1 = self.parse_expr()
        e2 = self.parse_expr()
        rel = self.expect(TokenType.RELOP, "Operador relacional esperado em COND")
        self.expect(TokenType.RPAREN, "')' esperado em COND")
        return AST.relop(rel.lexeme, e1, e2)

    # BLOCK -> '(' LIST ')'
    def parse_block(self) -> AST.ASTNode:
        self.expect(TokenType.LPAREN, "'(' esperado em BLOCK")
        lst = self.parse_list()
        self.expect(TokenType.RPAREN, "')' esperado em BLOCK")
        return lst  # LIST já retorna AST.block(...)

    # IF_STMT -> '(' COND BLOCK BLOCK IF ')'
    def parse_ifstmt(self) -> AST.ASTNode:
        self.expect(TokenType.LPAREN, "'(' esperado para IF")
        cond = self.parse_cond()
        blk_t = self.parse_block()
        blk_e = self.parse_block()
        self.expect(TokenType.IF, "IF esperado ao final do IF-RPN")
        self.expect(TokenType.RPAREN, "')' esperado ao final do IF")
        return AST.ifnode(cond, blk_t, blk_e)

    # WHILE_STMT -> '(' COND BLOCK WHILE ')'
    def parse_whilestmt(self) -> AST.ASTNode:
        self.expect(TokenType.LPAREN, "'(' esperado para WHILE")
        cond = self.parse_cond()
        blk = self.parse_block()
        self.expect(TokenType.WHILE, "WHILE esperado ao final do WHILE-RPN")
        self.expect(TokenType.RPAREN, "')' esperado ao final do WHILE")
        return AST.whilenode(cond, blk)

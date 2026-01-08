import streamlit as st
import ast
from graphviz import Digraph

# symbol table to hold variable types
class SymbolTable:
    def __init__(self):
        self.variables = {}
# add variable with its datatype
    def add(self, name, datatype):
        self.variables[name] = datatype
# get variable datatype
    def get(self, name):
        return self.variables.get(name, "undefined")
# get all variables
    def all(self):
        return self.variables

# semantic analyzer to infer types and check for errors
class SemanticAnalyzer(ast.NodeVisitor):
    # initialize symbol table and error list
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors = []
        self.statement_types = {}
# infer type of a node
    def infer_type(self, node, line):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, int):
                node.node_type = "int"
            elif isinstance(node.value, float):
                node.node_type = "float"
            elif isinstance(node.value, str):
                node.node_type = "string"
            else:
                node.node_type = "unknown"
            return node.node_type
# variable usage
        if isinstance(node, ast.Name):
            node.node_type = self.symbol_table.get(node.id)
            if node.node_type == "undefined":
                self.errors.append(
                    f"Line {line}: Variable '{node.id}' is not defined"
                )
            return node.node_type

# binary operations
        if isinstance(node, ast.BinOp):
            left = self.infer_type(node.left, line)
            right = self.infer_type(node.right, line)
# check for division by zero
            if isinstance(node.op, ast.Div):
                if isinstance(node.right, ast.Constant) and node.right.value == 0:
                    node.node_type = "type_error"
                    self.errors.append(f"Line {line}: Division by zero")
                    return node.node_type
# type compatibility check
            if left == right and left in ["int", "float"]:
                node.node_type = left
            else:
                node.node_type = "type_error"
                self.errors.append(
                    f"Line {line}: Cannot operate {left} with {right}"
                )
            return node.node_type
# comparison operations
        if isinstance(node, ast.Compare):
            left = self.infer_type(node.left, line)
            for comp in node.comparators:
                right = self.infer_type(comp, line)
                if left != right:
                    node.node_type = "type_error"
                    self.errors.append(
                        f"Line {line}: Type mismatch in comparison ({left} vs {right})"
                    )
                    return node.node_type
            node.node_type = "int"  # boolean-like
            return node.node_type

        node.node_type = "unknown"
        return node.node_type

# visit assignment nodes
    def visit_Assign(self, node):
        line = node.lineno
        value_type = self.infer_type(node.value, line)
# handle simple variable assignments
        if isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            self.symbol_table.add(name, value_type)
            node.targets[0].node_type = value_type
            self.statement_types[f"Line {line} (assign)"] = value_type
# handle unsupported assignments
        self.generic_visit(node)
# visit expression nodes
    def visit_Expr(self, node):
        line = node.lineno
        expr_type = self.infer_type(node.value, line)
        self.statement_types[f"Line {line} (expr)"] = expr_type
        self.generic_visit(node)
# visit if statement nodes
    def visit_If(self, node):
        line = node.lineno
        cond_type = self.infer_type(node.test, line)
# check if condition is numeric or boolean-like
        if cond_type not in ["int", "float"]:
            self.errors.append(
                f"Line {line}: If-condition must be numeric or boolean-like"
            )
# process body
        self.statement_types[f"Line {line} (if)"] = "control"
        for stmt in node.body:
            self.visit(stmt)
        for stmt in node.orelse:
            self.visit(stmt)

# visit while loop nodes
    def visit_While(self, node):
        line = node.lineno
        cond_type = self.infer_type(node.test, line)

# check if condition is numeric or boolean-like
        if cond_type not in ["int", "float"]:
            self.errors.append(
                f"Line {line}: While-condition must be numeric or boolean-like"
            )
# process body
        self.statement_types[f"Line {line} (while)"] = "control"
        for stmt in node.body:
            self.visit(stmt)

# analyze the entire tree
    def analyze(self, tree):
        self.visit(tree)
        return self.symbol_table.all(), self.statement_types, self.errors

# function to draw AST using graphviz
def draw_tree(tree, semantic=False):
    dot = Digraph()
    dot.attr(rankdir="TB")
    dot.attr("node", shape="box", style="filled,rounded", fontname="Helvetica")

# generate label for each node
    def label(node):
        lines = [type(node).__name__]
        if hasattr(node, "lineno"):
            lines.append(f"Line: {node.lineno}")
        if semantic and hasattr(node, "node_type"):
            lines.append(f"Type: {node.node_type}")
            lines.append(
                "Status: ERROR" if node.node_type == "type_error" else "Status: OK"
            )
        return "\n".join(lines)

# determine color based on node type
    def color(node):
        if semantic and hasattr(node, "node_type"):
            return "#f4b6b6" if node.node_type == "type_error" else "#b6d7f4"
        return "#eaeaea"

# recursive walk through AST
    def walk(node, parent=None):
        nid = str(id(node))
        dot.node(nid, label(node), fillcolor=color(node))
        if parent:
            dot.edge(parent, nid)

# iterate through fields of the node
        for _, value in ast.iter_fields(node):
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, ast.AST):
                        walk(item, nid)
            elif isinstance(value, ast.AST):
                walk(value, nid)
# start walking from the root
    walk(tree)
    # return the graphviz object
    return dot

# Streamlit UI
st.set_page_config(page_title="Syntax & Semantic Tree Tool", layout="wide")
st.title("Tree Construction Tool")

examples = {
    "Single Expression": "5 + 3",
    "Assignment": "x = 10",
    "If Statement": """x = 5
if x > 0:
    y = x + 1""",
    "While Loop": """i = 0
while i < 3:
    i = i + 1""",
    "Mixed Program": """x = 5
y = x * 2
if y > 5:
    z = y / 1"""
}
# initialize session state for code input
if "code" not in st.session_state:
    st.session_state.code = examples["Assignment"]
# example selection buttons
cols = st.columns(len(examples))
for col, (name, code) in zip(cols, examples.items()):
    with col:
        if st.button(name):
            st.session_state.code = code
# code input area
code = st.text_area(
    "Enter Small Set of programs :",
    value=st.session_state.code,
    height=200
)
# analyze button
if st.button("Analyze Program"):
    try:
        #code into SyntaxTree
        tree = ast.parse(code)
        analyzer = SemanticAnalyzer()
        symbols, stmt_types, errors = analyzer.analyze(tree)
# display code
        st.code(code, language="python")
# display semantic analysis results
        if errors:
            st.error("Semantic Errors Detected")
        else:
            st.success("Program is Semantically Correct")
# create tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs(
            ["Syntax Tree", "Semantic Tree", "Symbol Table", "Errors"]
        )

        with tab1:
            st.graphviz_chart(draw_tree(tree, semantic=False))

        with tab2:
            st.graphviz_chart(draw_tree(tree, semantic=True))

        with tab3:
            st.subheader("Symbol Table")
            st.json(symbols)
            st.subheader("Statement-wise Types")
            st.json(stmt_types)

        with tab4:
            if errors:
                for e in errors:
                    st.write("•", e)
            else:
                st.write("No errors found")

    except SyntaxError as e:
        st.error(f"Syntax Error: {e}")
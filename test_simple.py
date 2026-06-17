from core import Variable, Expression, Constraint, Relation, Strength
from solver import SimplexSolver

print("Test 1: x + y = 10, x - y = 4")
print("Expected: x=7, y=3")
solver = SimplexSolver()
x = Variable('x')
y = Variable('y')
solver._external_vars.add(x)
solver._external_vars.add(y)

expr1 = x + y - 10
c1 = Constraint(expr1, Relation.EQ, Strength.REQUIRED)
solver.add_constraint(c1)

expr2 = x - y - 4
c2 = Constraint(expr2, Relation.EQ, Strength.REQUIRED)
solver.add_constraint(c2)

solver._sync_external_vars()
print(f"Result: x={x.value:.3f}, y={y.value:.3f}")
print()

print("Test 2: x >= 0, y >= 0, x + y >= 10, minimize x + 2y")
print("Expected: x=10, y=0")
solver2 = SimplexSolver()
x2 = Variable('x')
y2 = Variable('y')
solver2._external_vars.add(x2)
solver2._external_vars.add(y2)

solver2.add_constraint(x2.ge(0))
solver2.add_constraint(y2.ge(0))
solver2.add_constraint((x2 + y2).ge(10))
solver2.add_constraint((x2 + 2 * y2).eq(0, Strength.WEAK))

solver2._sync_external_vars()
print(f"Result: x={x2.value:.3f}, y={y2.value:.3f}")
print(f"x + y = {x2.value + y2.value:.3f}")
print()

print("Test 3: x >= 100, x <= 200, x ~= 150 (strong), x ~= 180 (weak)")
print("Expected: x = 150")
solver3 = SimplexSolver()
x3 = Variable('x')
solver3._external_vars.add(x3)

solver3.add_constraint(x3.ge(100))
solver3.add_constraint(x3.le(200))
solver3.add_constraint(x3.eq(150, Strength.STRONG))
solver3.add_constraint(x3.eq(180, Strength.WEAK))

solver3._sync_external_vars()
print(f"Result: x={x3.value:.3f}")

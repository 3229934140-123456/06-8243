from core import Variable, Expression, Constraint, Relation, Strength
from solver import SimplexSolver
from layout import LayoutHelper, Rect


def example_basic_constraints():
    print("\n" + "=" * 60)
    print("Example 1: Basic Linear Constraints")
    print("=" * 60)

    solver = SimplexSolver()

    x = Variable('x')
    y = Variable('y')

    solver._external_vars.add(x)
    solver._external_vars.add(y)

    c1 = solver.add_constraint((x + y).eq(10))
    c2 = solver.add_constraint((x - y).eq(4))

    solver._sync_external_vars()

    print(f"x + y = 10")
    print(f"x - y = 4")
    print(f"Solution: x = {x.value:.1f}, y = {y.value:.1f}")
    print(f"Verify: x + y = {x.value + y.value:.1f}, x - y = {x.value - y.value:.1f}")


def example_inequality_constraints():
    print("\n" + "=" * 60)
    print("Example 2: Inequality Constraints (Minimization)")
    print("=" * 60)

    solver = SimplexSolver()

    x = Variable('x')
    y = Variable('y')

    solver._external_vars.add(x)
    solver._external_vars.add(y)

    solver.add_constraint((x + y).ge(10))
    solver.add_constraint((x - y).le(4))
    solver.add_constraint(x.ge(0))
    solver.add_constraint(y.ge(0))

    soft = (x + 2 * y).eq(0, Strength.WEAK)
    solver.add_constraint(soft)

    solver._sync_external_vars()

    print(f"Constraints:")
    print(f"  x + y >= 10")
    print(f"  x - y <= 4")
    print(f"  x >= 0, y >= 0")
    print(f"  Minimize: x + 2y (soft constraint)")
    print(f"Solution: x = {x.value:.1f}, y = {y.value:.1f}")
    print(f"  x + y = {x.value + y.value:.1f}")
    print(f"  x - y = {x.value - y.value:.1f}")


def example_priority_constraints():
    print("\n" + "=" * 60)
    print("Example 3: Priority-based Constraints")
    print("=" * 60)

    solver = SimplexSolver()

    width = Variable('width')
    solver._external_vars.add(width)

    solver.add_constraint(width.ge(100, Strength.REQUIRED))
    solver.add_constraint(width.le(200, Strength.REQUIRED))

    solver.add_constraint(width.eq(150, Strength.STRONG))

    solver.add_constraint(width.eq(180, Strength.WEAK))

    solver._sync_external_vars()

    print(f"Hard constraints: 100 <= width <= 200")
    print(f"Strong preference: width = 150")
    print(f"Weak preference: width = 180")
    print(f"Solution: width = {width.value:.1f}")
    print(f"(Strong constraint wins over weak)")


def example_conflict_detection():
    print("\n" + "=" * 60)
    print("Example 4: Constraint Conflict Handling")
    print("=" * 60)

    solver = SimplexSolver()

    x = Variable('x')
    solver._external_vars.add(x)

    solver.add_constraint(x.eq(10, Strength.REQUIRED))
    cid2 = solver.add_constraint(x.eq(20, Strength.STRONG))

    solver._sync_external_vars()

    print(f"Hard constraint: x = 10")
    print(f"Soft constraint (STRONG): x = 20")
    print(f"Solution: x = {x.value:.1f}")
    print(f"Soft constraint violation: {solver.constraint_violation(cid2):.1f}")
    print(f"(Hard constraint satisfied; soft constraint violated gracefully)")


def example_layout_center():
    print("\n" + "=" * 60)
    print("Example 5: Centered Box Layout")
    print("=" * 60)

    helper = LayoutHelper()

    container = helper.add_rect('container')
    inner = helper.add_rect('inner')

    helper.set_size(container, 400, 300)
    helper.pin_left(container, 0)
    helper.pin_top(container, 0)
    helper.set_size(inner, 100, 80)
    helper.center_in(inner, container)

    helper.solve()
    helper.print_layout()
    print(f"  inner centered: dx = {inner.center_x.value - container.center_x.value:.1f}, "
          f"dy = {inner.center_y.value - container.center_y.value:.1f}")


def example_layout_three_columns():
    print("\n" + "=" * 60)
    print("Example 6: Three Equal-Width Columns")
    print("=" * 60)

    helper = LayoutHelper()

    container = helper.add_rect('container')
    col1 = helper.add_rect('col1')
    col2 = helper.add_rect('col2')
    col3 = helper.add_rect('col3')

    helper.set_size(container, 600, 400)
    helper.pin_left(container, 0)
    helper.pin_top(container, 0)

    helper.equal_widths([col1, col2, col3])
    helper.align_top([col1, col2, col3])
    helper.align_bottom([col1, col2, col3])
    helper.set_height(col1, 400)

    helper.h_spacing([col1, col2, col3], 20)

    helper.pin_left(col1, 20)
    helper.pin_right(col3, 600 - 20)

    helper.solve()
    helper.print_layout()
    print(f"  Column widths: {col1.width.value:.1f}, {col2.width.value:.1f}, {col3.width.value:.1f}")
    print(f"  Each gap: 20.0")
    print(f"  Total: {col3.right.value - col1.left.value + 20:.1f} (should be ~600)")


def example_layout_even_distribution():
    print("\n" + "=" * 60)
    print("Example 7: Even Distribution (Equal Spacing)")
    print("=" * 60)

    helper = LayoutHelper()

    container = helper.add_rect('container')
    box1 = helper.add_rect('box1')
    box2 = helper.add_rect('box2')
    box3 = helper.add_rect('box3')

    helper.set_size(container, 500, 200)
    helper.pin_left(container, 0)
    helper.pin_top(container, 0)

    helper.set_size(box1, 60, 60)
    helper.set_size(box2, 80, 80)
    helper.set_size(box3, 100, 100)

    helper.align_center_y([box1, box2, box3, container])

    helper.distribute_horizontally([box1, box2, box3], container.left, container.right)

    helper.solve()
    helper.print_layout()

    gap1 = box1.left.value - container.left.value
    gap2 = box2.left.value - box1.right.value
    gap3 = box3.left.value - box2.right.value
    gap4 = container.right.value - box3.right.value
    print(f"  Gaps: {gap1:.1f}, {gap2:.1f}, {gap3:.1f}, {gap4:.1f} (should be equal)")


def example_incremental_update():
    print("\n" + "=" * 60)
    print("Example 8: Incremental Constraint Updates")
    print("=" * 60)

    helper = LayoutHelper()

    container = helper.add_rect('container')
    box = helper.add_rect('box')

    helper.set_size(container, 400, 300)
    helper.pin_left(container, 0)
    helper.pin_top(container, 0)
    helper.set_size(box, 100, 80)

    weak_center_ids = helper.center_in(box, container, Strength.WEAK)

    helper.solve()
    print("Initial state (centered, WEAK preference):")
    print(f"  box: left={box.left.value:.1f}, top={box.top.value:.1f}")

    strong_left_id = helper.pin_left(box, 50, Strength.STRONG)
    helper.solve()
    print("\nAfter adding 'left ~= 50' (STRONG):")
    print(f"  box: left={box.left.value:.1f}, top={box.top.value:.1f}")
    print("  (STRONG constraint overrides WEAK center preference)")

    helper.solver.remove_constraint(strong_left_id)
    helper.solve()
    print("\nAfter removing 'left ~= 50' constraint:")
    print(f"  box: left={box.left.value:.1f}, top={box.top.value:.1f}")
    print("  (WEAK center preference is satisfied again)")


def example_min_max_dimensions():
    print("\n" + "=" * 60)
    print("Example 9: Min/Max Dimensions")
    print("=" * 60)

    helper = LayoutHelper()

    box = helper.add_rect('box')

    helper.set_min_width(box, 50)
    helper.set_max_width(box, 200)
    helper.set_min_height(box, 30)
    helper.set_max_height(box, 150)

    helper.solver.add_constraint(box.width.eq(25, Strength.STRONG))
    helper.solver.add_constraint(box.height.eq(200, Strength.STRONG))

    helper.solve()
    print(f"Desired: width=25, height=200")
    print(f"Constraints: 50 <= width <= 200, 30 <= height <= 150")
    print(f"Result: width={box.width.value:.1f}, height={box.height.value:.1f}")
    print(f"(Width clamped to min 50, height clamped to max 150)")


def example_complex_layout():
    print("\n" + "=" * 60)
    print("Example 10: Complex App Layout")
    print("=" * 60)

    helper = LayoutHelper()

    window = helper.add_rect('window')
    sidebar = helper.add_rect('sidebar')
    content = helper.add_rect('content')
    header = helper.add_rect('header')
    body = helper.add_rect('body')
    footer = helper.add_rect('footer')

    helper.set_size(window, 800, 600)
    helper.pin_left(window, 0)
    helper.pin_top(window, 0)

    helper.set_width(sidebar, 200)
    helper.pin_left(sidebar, 0)
    helper.pin_top(sidebar, 0)
    helper.pin_bottom(sidebar, window.bottom)

    helper.pin_left(content, sidebar.right)
    helper.pin_right(content, window.right)
    helper.pin_top(content, 0)
    helper.pin_bottom(content, window.bottom)

    helper.set_height(header, 60)
    helper.pin_left(header, content.left)
    helper.pin_right(header, content.right)
    helper.pin_top(header, content.top)

    helper.set_height(footer, 40)
    helper.pin_left(footer, content.left)
    helper.pin_right(footer, content.right)
    helper.pin_bottom(footer, content.bottom)

    helper.pin_left(body, content.left)
    helper.pin_right(body, content.right)
    helper.pin_top(body, header.bottom)
    helper.pin_bottom(body, footer.top)

    helper.solve()
    helper.print_layout()

    print(f"\n  Sidebar area: {sidebar.width.value:.0f}x{sidebar.height.value:.0f}")
    print(f"  Header area: {header.width.value:.0f}x{header.height.value:.0f}")
    print(f"  Body area: {body.width.value:.0f}x{body.height.value:.0f}")
    print(f"  Footer area: {footer.width.value:.0f}x{footer.height.value:.0f}")
    print(f"  Content width: {content.width.value:.0f} (800 - 200 sidebar = 600)")
    print(f"  Body height: {body.height.value:.0f} (600 - 60 header - 40 footer = 500)")


if __name__ == '__main__':
    example_basic_constraints()
    example_inequality_constraints()
    example_priority_constraints()
    example_conflict_detection()
    example_layout_center()
    example_layout_three_columns()
    example_layout_even_distribution()
    example_incremental_update()
    example_min_max_dimensions()
    example_complex_layout()

    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)

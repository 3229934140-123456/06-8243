from core import Variable, Expression, Constraint, Relation, Strength
from solver import SimplexSolver


class Rect:
    def __init__(self, name):
        self.name = name
        self.left = Variable(f'{name}.left')
        self.right = Variable(f'{name}.right')
        self.top = Variable(f'{name}.top')
        self.bottom = Variable(f'{name}.bottom')
        self.width = Variable(f'{name}.width')
        self.height = Variable(f'{name}.height')
        self.center_x = Variable(f'{name}.centerX')
        self.center_y = Variable(f'{name}.centerY')

    def get_constraints(self):
        return [
            self.right.eq(self.left + self.width),
            self.bottom.eq(self.top + self.height),
            self.center_x.eq(self.left + self.width / 2),
            self.center_y.eq(self.top + self.height / 2),
        ]

    def __repr__(self):
        return (f"Rect({self.name}): "
                f"left={self.left.value:.1f}, top={self.top.value:.1f}, "
                f"width={self.width.value:.1f}, height={self.height.value:.1f}")


class LayoutHelper:
    def __init__(self, solver=None):
        self.solver = solver or SimplexSolver()
        self._rects = {}

    def add_rect(self, name):
        rect = Rect(name)
        self._rects[name] = rect
        self.solver.add_constraints(rect.get_constraints())
        for attr in ['left', 'right', 'top', 'bottom', 'width', 'height', 'center_x', 'center_y']:
            self.solver._external_vars.add(getattr(rect, attr))
        return rect

    def get_rect(self, name):
        return self._rects.get(name)

    def align_left(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.left.eq(first.left, strength))
        return self.solver.add_constraints(constraints)

    def align_right(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.right.eq(first.right, strength))
        return self.solver.add_constraints(constraints)

    def align_top(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.top.eq(first.top, strength))
        return self.solver.add_constraints(constraints)

    def align_bottom(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.bottom.eq(first.bottom, strength))
        return self.solver.add_constraints(constraints)

    def align_center_x(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.center_x.eq(first.center_x, strength))
        return self.solver.add_constraints(constraints)

    def align_center_y(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.center_y.eq(first.center_y, strength))
        return self.solver.add_constraints(constraints)

    def center_in(self, inner, outer, strength=Strength.REQUIRED):
        constraints = [
            inner.center_x.eq(outer.center_x, strength),
            inner.center_y.eq(outer.center_y, strength),
        ]
        return self.solver.add_constraints(constraints)

    def set_width(self, rect, width, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.width.eq(width, strength))

    def set_height(self, rect, height, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.height.eq(height, strength))

    def set_size(self, rect, width, height, strength=Strength.REQUIRED):
        return self.solver.add_constraints([
            rect.width.eq(width, strength),
            rect.height.eq(height, strength),
        ])

    def set_min_width(self, rect, min_width, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.width.ge(min_width, strength))

    def set_min_height(self, rect, min_height, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.height.ge(min_height, strength))

    def set_max_width(self, rect, max_width, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.width.le(max_width, strength))

    def set_max_height(self, rect, max_height, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.height.le(max_height, strength))

    def h_spacing(self, rects, spacing, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        constraints = []
        for i in range(len(rects) - 1):
            left_rect = rects[i]
            right_rect = rects[i + 1]
            constraints.append(right_rect.left.eq(left_rect.right + spacing, strength))
        return self.solver.add_constraints(constraints)

    def v_spacing(self, rects, spacing, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        constraints = []
        for i in range(len(rects) - 1):
            top_rect = rects[i]
            bottom_rect = rects[i + 1]
            constraints.append(bottom_rect.top.eq(top_rect.bottom + spacing, strength))
        return self.solver.add_constraints(constraints)

    def equal_widths(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.width.eq(first.width, strength))
        return self.solver.add_constraints(constraints)

    def equal_heights(self, rects, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        first = rects[0]
        constraints = []
        for r in rects[1:]:
            constraints.append(r.height.eq(first.height, strength))
        return self.solver.add_constraints(constraints)

    def distribute_horizontally(self, rects, container_left, container_right, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        constraints = []
        n = len(rects)
        gap_width = Variable('h_gap_width')
        constraints.append(rects[0].left.eq(container_left + gap_width, strength))
        for i in range(n - 1):
            constraints.append(rects[i + 1].left.eq(rects[i].right + gap_width, strength))
        constraints.append(container_right.eq(rects[-1].right + gap_width, strength))
        constraints.append(gap_width.ge(0, Strength.REQUIRED))
        self.solver._external_vars.add(gap_width)
        return self.solver.add_constraints(constraints)

    def distribute_vertically(self, rects, container_top, container_bottom, strength=Strength.REQUIRED):
        if len(rects) < 2:
            return []
        constraints = []
        n = len(rects)
        gap_height = Variable('v_gap_height')
        constraints.append(rects[0].top.eq(container_top + gap_height, strength))
        for i in range(n - 1):
            constraints.append(rects[i + 1].top.eq(rects[i].bottom + gap_height, strength))
        constraints.append(container_bottom.eq(rects[-1].bottom + gap_height, strength))
        constraints.append(gap_height.ge(0, Strength.REQUIRED))
        self.solver._external_vars.add(gap_height)
        return self.solver.add_constraints(constraints)

    def pin_left(self, rect, value, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.left.eq(value, strength))

    def pin_right(self, rect, value, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.right.eq(value, strength))

    def pin_top(self, rect, value, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.top.eq(value, strength))

    def pin_bottom(self, rect, value, strength=Strength.REQUIRED):
        return self.solver.add_constraint(rect.bottom.eq(value, strength))

    def contain_in(self, inner, outer, padding=0, strength=Strength.REQUIRED):
        constraints = [
            inner.left.ge(outer.left + padding, strength),
            inner.right.le(outer.right - padding, strength),
            inner.top.ge(outer.top + padding, strength),
            inner.bottom.le(outer.bottom - padding, strength),
        ]
        return self.solver.add_constraints(constraints)

    def solve(self):
        return self.solver.solve()

    def print_layout(self):
        print("=== Layout Result ===")
        for name, rect in sorted(self._rects.items()):
            print(f"  {rect}")
            print(f"    center: ({rect.center_x.value:.1f}, {rect.center_y.value:.1f})")

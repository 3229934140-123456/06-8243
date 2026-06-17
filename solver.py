from core import Variable, Expression, Constraint, Relation, Strength


class _SlackVariable(Variable):
    def __init__(self, name=''):
        super().__init__(name)
        self._is_external = False
        self._is_restricted = True


class _ErrorVariable(Variable):
    def __init__(self, name=''):
        super().__init__(name)
        self._is_external = False
        self._is_restricted = True


class _ObjectiveVariable(Variable):
    def __init__(self, name='z'):
        super().__init__(name)
        self._is_external = False
        self._is_restricted = False


class ConstraintError(Exception):
    pass


class SimplexSolver:
    def __init__(self, epsilon=1e-8):
        self.epsilon = epsilon
        self._rows = {}
        self._columns = {}
        self._external_vars = set()
        self._constraint_info = {}
        self._objective_var = _ObjectiveVariable('z')
        self._next_id = 0
        self._infeasible = False
        self._rows[self._objective_var] = Expression()

    def _note_column(self, var, row_var):
        if var not in self._columns:
            self._columns[var] = set()
        self._columns[var].add(row_var)

    def _remove_column_ref(self, var, row_var):
        if var in self._columns:
            self._columns[var].discard(row_var)
            if not self._columns[var]:
                del self._columns[var]

    def _add_row(self, row_var, expr):
        self._substitute_basic_vars(expr)
        self._rows[row_var] = expr
        for v in expr.terms:
            self._note_column(v, row_var)

    def _remove_row(self, row_var):
        expr = self._rows.pop(row_var, None)
        if expr is not None:
            for v in list(expr.terms.keys()):
                self._remove_column_ref(v, row_var)
        return expr

    def _substitute_basic_vars(self, expr):
        changed = True
        while changed:
            changed = False
            basic_vars_in_expr = []
            for v in list(expr.terms.keys()):
                if v in self._rows and v != self._objective_var:
                    basic_vars_in_expr.append(v)
            for v in basic_vars_in_expr:
                if v not in expr.terms:
                    continue
                if v not in self._rows:
                    continue
                row_expr = self._rows[v]
                coeff = expr.terms[v]
                del expr.terms[v]
                self._remove_column_ref(v, None)
                expr.constant += coeff * row_expr.constant
                for v2, c2 in row_expr.terms.items():
                    new_c = coeff * c2
                    if v2 in expr.terms:
                        expr.terms[v2] += new_c
                        if abs(expr.terms[v2]) < self.epsilon:
                            del expr.terms[v2]
                    else:
                        if abs(new_c) >= self.epsilon:
                            expr.terms[v2] = new_c
                changed = True
        return expr

    def _is_restricted(self, var):
        if var == self._objective_var:
            return False
        return getattr(var, '_is_restricted', True)

    def _get_var_value(self, var):
        if var in self._rows:
            return self._rows[var].constant
        return 0.0

    def _var_key(self, var):
        return var.name

    def _pivot(self, entering, leaving):
        row_expr = self._remove_row(leaving)
        if row_expr is None:
            raise ValueError(f"Leaving variable {leaving.name} not in rows")

        coeff = row_expr.terms.get(entering, 0.0)
        if abs(coeff) < self.epsilon:
            raise ValueError(f"Cannot pivot: {entering.name} not in row for {leaving.name}")

        new_expr = Expression()
        new_expr.constant = -row_expr.constant / coeff
        new_expr.terms[leaving] = 1.0 / coeff
        for v, c in row_expr.terms.items():
            if v == entering:
                continue
            new_expr.terms[v] = -c / coeff

        self._substitute_out(entering, new_expr)
        self._add_row(entering, new_expr)

    def _substitute_out(self, var, expr):
        row_vars = list(self._columns.get(var, set()))
        for row_var in row_vars:
            if row_var not in self._rows:
                continue
            row_expr = self._rows[row_var]
            coeff = row_expr.terms.get(var, 0.0)
            if abs(coeff) < self.epsilon:
                continue
            del row_expr.terms[var]
            self._remove_column_ref(var, row_var)
            row_expr.constant += coeff * expr.constant
            for v, c in expr.terms.items():
                new_c = coeff * c
                if v in row_expr.terms:
                    row_expr.terms[v] += new_c
                    if abs(row_expr.terms[v]) < self.epsilon:
                        del row_expr.terms[v]
                        self._remove_column_ref(v, row_var)
                else:
                    if abs(new_c) >= self.epsilon:
                        row_expr.terms[v] = new_c
                        self._note_column(v, row_var)
        if var in self._columns:
            del self._columns[var]

    def _choose_entering_primal(self):
        obj_expr = self._rows[self._objective_var]
        best = None
        best_coeff = 0
        for var, coeff in obj_expr.terms.items():
            if var == self._objective_var:
                continue
            if coeff < -self.epsilon:
                if best is None or coeff < best_coeff - self.epsilon or \
                   (abs(coeff - best_coeff) < self.epsilon and
                    self._var_key(var) < self._var_key(best)):
                    best = var
                    best_coeff = coeff
        return best

    def _choose_leaving_primal(self, entering):
        min_ratio = float('inf')
        best = None
        for row_var, row_expr in self._rows.items():
            if row_var == self._objective_var:
                continue
            if not self._is_restricted(row_var):
                continue
            coeff = row_expr.terms.get(entering, 0.0)
            if coeff < -self.epsilon:
                ratio = -row_expr.constant / coeff
                if ratio < min_ratio - self.epsilon or \
                   (abs(ratio - min_ratio) < self.epsilon and
                    (best is None or self._var_key(row_var) < self._var_key(best))):
                    min_ratio = ratio
                    best = row_var
        return best

    def _optimize_primal(self):
        while True:
            entering = self._choose_entering_primal()
            if entering is None:
                break
            leaving = self._choose_leaving_primal(entering)
            if leaving is None:
                break
            self._pivot(entering, leaving)

    def _choose_leaving_dual(self):
        worst = None
        worst_val = 0
        for row_var, row_expr in self._rows.items():
            if row_var == self._objective_var:
                continue
            if not self._is_restricted(row_var):
                continue
            val = row_expr.constant
            if val < -self.epsilon:
                if worst is None or val < worst_val - self.epsilon or \
                   (abs(val - worst_val) < self.epsilon and
                    self._var_key(row_var) < self._var_key(worst)):
                    worst = row_var
                    worst_val = val
        return worst

    def _choose_entering_dual(self, leaving):
        obj_expr = self._rows[self._objective_var]
        row_expr = self._rows[leaving]
        min_ratio = float('inf')
        best = None
        for var, coeff in row_expr.terms.items():
            if var == self._objective_var:
                continue
            if coeff > self.epsilon:
                obj_coeff = obj_expr.terms.get(var, 0.0)
                ratio = obj_coeff / coeff
                if best is None or ratio < min_ratio - self.epsilon or \
                   (abs(ratio - min_ratio) < self.epsilon and
                    self._var_key(var) < self._var_key(best)):
                    min_ratio = ratio
                    best = var
        return best

    def _optimize_dual(self):
        while True:
            leaving = self._choose_leaving_dual()
            if leaving is None:
                break
            entering = self._choose_entering_dual(leaving)
            if entering is None:
                self._infeasible = True
                break
            self._pivot(entering, leaving)

    def _is_primal_feasible(self):
        for row_var, row_expr in self._rows.items():
            if row_var == self._objective_var:
                continue
            if self._is_restricted(row_var):
                if row_expr.constant < -self.epsilon:
                    return False
        return True

    def _optimize(self):
        self._infeasible = False
        if not self._is_primal_feasible():
            self._optimize_dual()
            if self._infeasible:
                return
        self._optimize_primal()
        self._check_required_violations()

    def _check_required_violations(self):
        for cid, info in self._constraint_info.items():
            constraint = info['constraint']
            if constraint.strength == Strength.REQUIRED:
                ep = info.get('error_plus')
                em = info.get('error_minus')
                if ep:
                    ep_val = self._get_var_value(ep)
                    if ep_val > self.epsilon:
                        self._infeasible = True
                        return
                if constraint.relation == Relation.EQ and em:
                    em_val = self._get_var_value(em)
                    if em_val > self.epsilon:
                        self._infeasible = True
                        return

    def solve(self):
        self._sync_external_vars()
        return not self._infeasible

    def add_constraint(self, constraint):
        self._next_id += 1
        cid = self._next_id

        expr = constraint.expression.copy()
        is_eq = constraint.relation == Relation.EQ
        is_ge = constraint.relation == Relation.GE
        strength = constraint.strength

        info = {
            'constraint': constraint,
            'marker': None,
            'error_plus': None,
            'error_minus': None,
            'positive_vars': set(),
        }

        if is_ge:
            expr = -expr

        ep = _ErrorVariable(f'ep{cid}')
        em = _ErrorVariable(f'em{cid}')
        info['error_plus'] = ep
        info['error_minus'] = em
        info['positive_vars'].add(ep)
        info['positive_vars'].add(em)

        if is_eq:
            if expr.constant >= 0:
                info['marker'] = ep
                row_expr = Expression()
                row_expr.constant = expr.constant
                for v, c in expr.terms.items():
                    row_expr.terms[v] = c
                row_expr.terms[em] = 1.0
                self._add_row(ep, row_expr)
            else:
                info['marker'] = em
                row_expr = Expression()
                row_expr.constant = -expr.constant
                for v, c in expr.terms.items():
                    row_expr.terms[v] = -c
                row_expr.terms[ep] = 1.0
                self._add_row(em, row_expr)
            self._add_to_objective(ep, strength)
            self._add_to_objective(em, strength)
        else:
            if expr.constant <= 0:
                info['marker'] = em
                row_expr = Expression()
                row_expr.constant = -expr.constant
                for v, c in expr.terms.items():
                    row_expr.terms[v] = -c
                row_expr.terms[ep] = 1.0
                self._add_row(em, row_expr)
            else:
                info['marker'] = ep
                row_expr = Expression()
                row_expr.constant = expr.constant
                for v, c in expr.terms.items():
                    row_expr.terms[v] = c
                row_expr.terms[em] = 1.0
                self._add_row(ep, row_expr)
            self._add_to_objective(ep, strength)

        self._constraint_info[cid] = info
        self._optimize()
        self._sync_external_vars()
        return cid

    def _add_to_objective(self, var, weight):
        if var in self._rows:
            row_expr = self._rows[var]
            obj_expr = self._rows[self._objective_var]
            obj_expr.constant += weight * row_expr.constant
            for v, c in row_expr.terms.items():
                new_c = weight * c
                if v in obj_expr.terms:
                    obj_expr.terms[v] += new_c
                    if abs(obj_expr.terms[v]) < self.epsilon:
                        del obj_expr.terms[v]
                        self._remove_column_ref(v, self._objective_var)
                else:
                    if abs(new_c) >= self.epsilon:
                        obj_expr.terms[v] = new_c
                        self._note_column(v, self._objective_var)
        else:
            obj_expr = self._rows[self._objective_var]
            current = obj_expr.terms.get(var, 0.0)
            new_val = current + weight
            if abs(new_val) < self.epsilon:
                if var in obj_expr.terms:
                    del obj_expr.terms[var]
                    self._remove_column_ref(var, self._objective_var)
            else:
                obj_expr.terms[var] = new_val
                self._note_column(var, self._objective_var)

    def remove_constraint(self, constraint_id):
        if constraint_id not in self._constraint_info:
            return False

        info = self._constraint_info[constraint_id]

        ep = info.get('error_plus')
        em = info.get('error_minus')
        marker = info.get('marker')

        if marker and marker not in self._rows:
            self._make_var_basic(marker)

        if marker and marker in self._rows:
            self._remove_row(marker)

        if ep:
            self._remove_var_from_objective(ep)
            if ep in self._columns:
                del self._columns[ep]
            if ep in self._rows:
                self._remove_row(ep)

        if em:
            self._remove_var_from_objective(em)
            if em in self._columns:
                del self._columns[em]
            if em in self._rows:
                self._remove_row(em)

        for var in info['positive_vars']:
            if var in self._rows:
                self._remove_row(var)
            if var in self._columns:
                del self._columns[var]

        del self._constraint_info[constraint_id]
        self._optimize()
        self._sync_external_vars()
        return True

    def _make_var_basic(self, var):
        if var in self._rows:
            return
        rows_with_var = list(self._columns.get(var, set()))
        if not rows_with_var:
            return
        best = None
        best_ratio = float('inf')
        for row_var in rows_with_var:
            if row_var == self._objective_var:
                continue
            if row_var not in self._rows:
                continue
            row_expr = self._rows[row_var]
            coeff = row_expr.terms.get(var, 0.0)
            if abs(coeff) < self.epsilon:
                continue
            if self._is_restricted(row_var):
                if coeff > self.epsilon:
                    ratio = row_expr.constant / coeff
                    if ratio < best_ratio:
                        best_ratio = ratio
                        best = row_var
                elif coeff < -self.epsilon:
                    ratio = -row_expr.constant / coeff
                    if ratio < best_ratio:
                        best_ratio = ratio
                        best = row_var
            else:
                best = row_var
                break
        if best is None:
            best = rows_with_var[0]
            if best == self._objective_var and len(rows_with_var) > 1:
                best = rows_with_var[1]
        if best and best != self._objective_var:
            self._pivot(var, best)

    def _remove_var_from_objective(self, var):
        obj_expr = self._rows[self._objective_var]
        if var in obj_expr.terms:
            del obj_expr.terms[var]
            self._remove_column_ref(var, self._objective_var)

    def _make_marker_nonbasic(self, marker):
        obj_expr = self._rows[self._objective_var]
        if marker in obj_expr.terms:
            pass
        else:
            pass

        best = None
        best_coeff = None
        row_expr = self._rows[marker]
        for v, c in row_expr.terms.items():
            if v == self._objective_var:
                continue
            if self._is_restricted(v):
                if c > self.epsilon or c < -self.epsilon:
                    if best is None:
                        best = v
                        best_coeff = c
                        break
        if best is None:
            for v, c in row_expr.terms.items():
                if v == self._objective_var:
                    continue
                best = v
                best_coeff = c
                break
        if best is not None:
            self._pivot(best, marker)

    def add_constraints(self, constraints):
        return [self.add_constraint(c) for c in constraints]

    def remove_constraints(self, ids):
        for cid in ids:
            self.remove_constraint(cid)

    def suggest_value(self, var, value):
        if var not in self._external_vars:
            self._external_vars.add(var)

        if var in self._rows:
            row_expr = self._rows[var]
            delta = value - row_expr.constant
            row_expr.constant = value
            for rv, re in self._rows.items():
                if rv == var:
                    continue
                coeff = re.terms.get(var, 0.0)
                if abs(coeff) > self.epsilon:
                    re.constant += coeff * delta
        else:
            pass

        self._optimize()
        self._sync_external_vars()

    def _sync_external_vars(self):
        for var in self._external_vars:
            var.value = self._get_var_value(var)

    def get_variable_value(self, var):
        return self._get_var_value(var)

    def constraint_violation(self, cid):
        if cid not in self._constraint_info:
            return 0.0
        info = self._constraint_info[cid]
        ep = info.get('error_plus')
        em = info.get('error_minus')
        if ep and em:
            return self._get_var_value(ep) + self._get_var_value(em)
        return 0.0

    def is_infeasible(self):
        return self._infeasible

    def dump(self):
        lines = ["=== Simplex Tableau ==="]
        for var, expr in sorted(self._rows.items(), key=lambda x: x[0].name):
            lines.append(f"  {var.name:<10} = {expr}")
        lines.append("")
        lines.append("Columns:")
        for var in sorted(self._columns.keys(), key=lambda x: x.name):
            rows = sorted(self._columns[var], key=lambda x: x.name)
            lines.append(f"  {var.name:<10}: {[r.name for r in rows]}")
        lines.append("")
        lines.append("External variables:")
        for var in sorted(self._external_vars, key=lambda x: x.name):
            lines.append(f"  {var.name:<10} = {self._get_var_value(var):.3f}")
        lines.append("")
        lines.append(f"Primal feasible: {self._is_primal_feasible()}")
        return "\n".join(lines)

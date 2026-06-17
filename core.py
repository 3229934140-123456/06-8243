from enum import Enum


class Relation(Enum):
    EQ = '='
    LE = '<='
    GE = '>='


class Strength:
    REQUIRED = 1e12
    STRONG = 1e6
    MEDIUM = 1e3
    WEAK = 1.0

    @staticmethod
    def is_required(strength):
        return strength >= Strength.REQUIRED * 0.5


class Variable:
    def __init__(self, name='', value=0.0):
        self.name = name
        self._value = float(value)
        self._is_external = True
        self._id = id(self)

    def __hash__(self):
        return self._id

    def __eq__(self, other):
        if isinstance(other, Variable):
            return self._id == other._id
        return NotImplemented

    def __lt__(self, other):
        if isinstance(other, Variable):
            return self._id < other._id
        return NotImplemented

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, v):
        self._value = float(v)

    def __repr__(self):
        return f"Variable({self.name}={self._value:.3f})"

    def __str__(self):
        return self.name or f"var_{id(self)}"

    def __add__(self, other):
        if isinstance(other, (int, float)):
            return Expression({self: 1.0}, float(other))
        elif isinstance(other, Variable):
            return Expression({self: 1.0, other: 1.0}, 0.0)
        elif isinstance(other, Expression):
            return other + self
        return NotImplemented

    def __radd__(self, other):
        return self.__add__(other)

    def __sub__(self, other):
        if isinstance(other, (int, float)):
            return Expression({self: 1.0}, -float(other))
        elif isinstance(other, Variable):
            return Expression({self: 1.0, other: -1.0}, 0.0)
        elif isinstance(other, Expression):
            return Expression({self: 1.0}, 0.0) - other
        return NotImplemented

    def __rsub__(self, other):
        if isinstance(other, (int, float)):
            return Expression({self: -1.0}, float(other))
        elif isinstance(other, Variable):
            return Expression({self: -1.0, other: 1.0}, 0.0)
        return NotImplemented

    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Expression({self: float(other)}, 0.0)
        return NotImplemented

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, (int, float)):
            return Expression({self: 1.0 / float(other)}, 0.0)
        return NotImplemented

    def __neg__(self):
        return Expression({self: -1.0}, 0.0)

    def eq(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.EQ, strength)
        raise TypeError(f"Cannot compare Variable with {type(other)}")

    def le(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.LE, strength)
        raise TypeError(f"Cannot compare Variable with {type(other)}")

    def ge(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.GE, strength)
        raise TypeError(f"Cannot compare Variable with {type(other)}")


class Expression:
    def __init__(self, terms=None, constant=0.0):
        self.terms = {}
        if terms is not None:
            for var, coeff in terms.items():
                if abs(coeff) > 1e-12:
                    self.terms[var] = coeff
        self.constant = float(constant)

    def copy(self):
        return Expression(dict(self.terms), self.constant)

    def evaluate(self):
        result = self.constant
        for var, coeff in self.terms.items():
            result += coeff * var.value
        return result

    def __repr__(self):
        parts = []
        for var, coeff in sorted(self.terms.items(), key=lambda x: str(x[0])):
            if abs(coeff - 1.0) < 1e-12:
                parts.append(f"+{var}")
            elif abs(coeff + 1.0) < 1e-12:
                parts.append(f"-{var}")
            elif coeff > 0:
                parts.append(f"+{coeff:.2f}*{var}")
            else:
                parts.append(f"{coeff:.2f}*{var}")
        if abs(self.constant) > 1e-12:
            if self.constant > 0:
                parts.append(f"+{self.constant:.2f}")
            else:
                parts.append(f"{self.constant:.2f}")
        if not parts:
            return "0"
        result = " ".join(parts)
        if result.startswith("+"):
            result = result[1:]
        return result

    def __add__(self, other):
        result = self.copy()
        if isinstance(other, (int, float)):
            result.constant += float(other)
        elif isinstance(other, Variable):
            result._add_term(other, 1.0)
        elif isinstance(other, Expression):
            result.constant += other.constant
            for var, coeff in other.terms.items():
                result._add_term(var, coeff)
        else:
            return NotImplemented
        return result

    def __radd__(self, other):
        return self.__add__(other)

    def __sub__(self, other):
        result = self.copy()
        if isinstance(other, (int, float)):
            result.constant -= float(other)
        elif isinstance(other, Variable):
            result._add_term(other, -1.0)
        elif isinstance(other, Expression):
            result.constant -= other.constant
            for var, coeff in other.terms.items():
                result._add_term(var, -coeff)
        else:
            return NotImplemented
        return result

    def __rsub__(self, other):
        if isinstance(other, (int, float)):
            result = Expression(constant=float(other))
            for var, coeff in self.terms.items():
                result._add_term(var, -coeff)
            result.constant -= self.constant
            return result
        elif isinstance(other, Variable):
            result = Expression({other: 1.0}, 0.0)
            return result - self
        return NotImplemented

    def __mul__(self, other):
        if isinstance(other, (int, float)):
            scalar = float(other)
            result = self.copy()
            result.constant *= scalar
            for var in result.terms:
                result.terms[var] *= scalar
            return result
        return NotImplemented

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, (int, float)):
            return self.__mul__(1.0 / float(other))
        return NotImplemented

    def __neg__(self):
        return self * -1.0

    def _add_term(self, var, coeff):
        if var in self.terms:
            new_coeff = self.terms[var] + coeff
            if abs(new_coeff) < 1e-12:
                del self.terms[var]
            else:
                self.terms[var] = new_coeff
        else:
            if abs(coeff) > 1e-12:
                self.terms[var] = coeff

    def _substitute_out(self, var, expr):
        coeff = self.terms.pop(var, 0.0)
        if coeff != 0.0:
            self.constant += coeff * expr.constant
            for v, c in expr.terms.items():
                self._add_term(v, coeff * c)

    def _solve_for(self, var):
        coeff = self.terms.get(var, 0.0)
        if abs(coeff) < 1e-12:
            raise ValueError(f"Variable {var} not in expression")
        reciprocal = 1.0 / coeff
        del self.terms[var]
        self.constant *= -reciprocal
        for v in list(self.terms.keys()):
            self.terms[v] *= -reciprocal
        self.terms[var] = reciprocal

    def eq(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.EQ, strength)
        raise TypeError(f"Cannot compare Expression with {type(other)}")

    def le(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.LE, strength)
        raise TypeError(f"Cannot compare Expression with {type(other)}")

    def ge(self, other, strength=Strength.REQUIRED):
        if isinstance(other, (int, float, Variable, Expression)):
            return Constraint(self - other, Relation.GE, strength)
        raise TypeError(f"Cannot compare Expression with {type(other)}")


class Constraint:
    def __init__(self, expr, relation=Relation.EQ, strength=Strength.REQUIRED):
        if isinstance(expr, (int, float)):
            expr = Expression(constant=float(expr))
        elif isinstance(expr, Variable):
            expr = Expression({expr: 1.0}, 0.0)
        self.expression = expr.copy()
        self.relation = relation
        self.strength = strength

    @property
    def is_inequality(self):
        return self.relation != Relation.EQ

    @property
    def is_required(self):
        return Strength.is_required(self.strength)

    def __repr__(self):
        strength_str = "REQUIRED" if self.is_required else f"{self.strength:.0f}"
        return f"Constraint({self.expression} {self.relation.value} 0 | {strength_str})"

    def __str__(self):
        return self.__repr__()

    def with_strength(self, strength):
        return Constraint(self.expression, self.relation, strength)

    def __or__(self, strength):
        return self.with_strength(strength)

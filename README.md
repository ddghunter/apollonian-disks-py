# apollonian-disks

A Python library for working with **Apollonian geometry** using the Kocik disk formalism.

This package provides a mathematically consistent representation of disks, half-planes, and points, along with tools for computing geometric relationships such as tangency, orthogonality, and Descartes conjugacy.

---

## 📌 Features

- Unified representation of:
  - Disks
  - Half-planes
  - Points
- Exact geometric relationships via an inner product structure
- Conversion between Euclidean and normalized (Kocik) coordinates
- Support for:
  - Tangency detection
  - Perpendicularity
  - Descartes conjugates
- Clean, immutable data model
- Designed for extension into:
  - Apollonian packings
  - Symbolic geometry (SymPy)
  - High-performance computation (NumPy)

---

## ✨ Design Highlights

- Unified representation of edge cases (disks, half-planes, and points)
- Inner-product-based geometry (avoids branching logic)
- Designed to support both exact (symbolic) and numerical computation
- Parallel implementations in TypeScript and Python

---

## 📦 Installation

```bash
pip install apollonian-disks
```

---

## 🚀 Quick Example

```python
from apollonian_disks import KocikDisk, EuclideanDisk

d1 = KocikDisk.from_euclidean(EuclideanDisk(0, 0, 1))
d2 = KocikDisk.from_euclidean(EuclideanDisk(2, 0, 1))

print(d1.is_tangent_to(d2))  # True
print(d1.point_of_tangency_with(d2)) # (1, 0)
```

---

## 🧠 The Kocik Disk Model

Each disk is represented by three primary quantities:

- $\left( \dot{x}, \text{ } \dot{y} \right)$ — normalized center coordinates $\left( \frac{x}{r}, \text{ } \frac{y}{r} \right)$
- $\beta$ — signed curvature $\left( \pm \frac{1}{r} \right)$ based on orientation

From these, additional geometric quantities are derived:


* Radius:
    $\text{ } r = \frac{1}{|\beta|}$
* Euclidean center:
    $\text{ } \left( x = \frac{\dot{x}}{|\beta|}, \text{ } y = \frac{\dot{y}}{|\beta|} \right)$
* Co-curvature: $\text{ } \gamma = \frac{\dot{x}^2 + \dot{y}^2 - 1}{\beta}$
* Kocik embedding:
    $\text{ } \left[ \dot{x}, \dot{y}, \beta, \gamma \right]$
* Minkowski-style embedding:
    $\text{ } \left[ \dot{x}, \dot{y}, \frac{\beta - \gamma}{2}, \frac{\beta + \gamma}{2} \right]$

<br>

This reduces geometric relationships to a simple inner product calculation.

---

## 🔗 Geometric Relationships

Given two disks `d1` and `d2`, define:
```python
d1.inner_product(d2)
```

This value determines the relationship:
|   Relationship    | Value |
|-------------------|-------|
|Tangent            |  -1   |
|Perpendicular      |  $\text{ }$ 0   |  
|Descartes Conjugate|  -7   |

---

## 🧩 Geometry Types

Each disk is classified as:
```python
d.geometry
# "disk" | "half-plane" | "point"
```

---

## 🔄 Euclidean Conversion

Convert between representations:
```python
k = KocikDisk.from_euclidean(...)
e = k.to_euclidean_disk()

print(e.x, e.y, e.r)
```

---

## 🧪 Exact vs Numerical Computation

The core API is designed to work with standard Python arithmetic, allowing future support for:

- `float` (default)
- `fractions.Fraction` (exact rational arithmetic)
- `sympy` (symbolic computation)

Optional extensions may include:

- `NumPy` for vectorized computations
- `SymPy` for symbolic manipulation

---

## 🧱 Project Structure

```
apollonian_disks/
├── disk.py
├── types.py
├── settings.py
└── validate.py
```

---

## 🎯 Roadmap

- Apollonian gasket generation
- NumPy-accelerated batch operations
- SymPy symbolic extensions
- Visualization tools

---

## 📖 Background

This library is inspired by the geometric formalism of Kocik disks, which embed circle geometry into a higher-dimensional inner product space. This enables a unified treatment of:

- Circles
- Lines (half-planes)
- Points

and provides a natural framework for studying Apollonian packings and related structures.

---

## 🤝 Contributing

Contributions are welcome. If you’re interested in:

- geometry
- mathematical physics
- computational math

feel free to open an issue or submit a pull request.

---

## 📜 License

MIT License

---

## 🔬 Author Notes

This project is part of a broader exploration into geometric structures underlying Apollonian packings and their connections to algebraic and physical frameworks.

More to come...
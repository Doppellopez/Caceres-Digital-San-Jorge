using System;
using System.Collections.Generic;

namespace Qazrix.Simulation.World
{
    /// <summary>
    /// Planta de un edificio modelado a mano (lógica pura): polígonos en el sistema del modelo (x este, y norte) y la
    /// colocación que los lleva a Z01. Decide si un punto de Z01 cae bajo la planta, para retirar el volumen del LiDAR
    /// que ocupaba ese solar (Concatedral de Santa María).
    /// </summary>
    public sealed class FootprintArea
    {
        private readonly List<double[]> _polygons; // x0, y0, x1, y1, ... por polígono
        private readonly double _cos, _sin;

        public double LocalX { get; }
        public double LocalZ { get; }
        public double YawDegrees { get; }

        public FootprintArea(double localX, double localZ, double yawDegrees, List<double[]> polygons)
        {
            if (polygons == null || polygons.Count == 0) throw new ArgumentException("Falta al menos un polígono.", nameof(polygons));
            foreach (double[] p in polygons)
                if (p.Length < 6 || p.Length % 2 != 0) throw new ArgumentException("Cada polígono necesita tres puntos o más.", nameof(polygons));
            LocalX = localX;
            LocalZ = localZ;
            YawDegrees = yawDegrees;
            _polygons = polygons;
            double theta = -yawDegrees * Math.PI / 180.0;
            _cos = Math.Cos(theta);
            _sin = Math.Sin(theta);
        }

        public Vec2 ToLocal(double modelX, double modelY) =>
            new Vec2(LocalX + _cos * modelX - _sin * modelY, LocalZ + _sin * modelX + _cos * modelY);

        public Vec2 ToModel(double x, double z)
        {
            double dx = x - LocalX, dz = z - LocalZ;
            return new Vec2(_cos * dx + _sin * dz, -_sin * dx + _cos * dz);
        }

        /// <summary>¿Cae el punto (en Z01) dentro de alguno de los polígonos? (par-impar)</summary>
        public bool Contains(double x, double z)
        {
            Vec2 m = ToModel(x, z);
            foreach (double[] poly in _polygons)
            {
                bool inside = false;
                int n = poly.Length / 2;
                for (int i = 0, j = n - 1; i < n; j = i++)
                {
                    double xi = poly[i * 2], yi = poly[i * 2 + 1], xj = poly[j * 2], yj = poly[j * 2 + 1];
                    if ((yi > m.Z) != (yj > m.Z) && m.X < (xj - xi) * (m.Z - yi) / (yj - yi) + xi) inside = !inside;
                }
                if (inside) return true;
            }
            return false;
        }
    }
}

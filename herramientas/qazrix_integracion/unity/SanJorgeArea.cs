using System;
using System.Collections.Generic;

namespace Qazrix.Simulation.World
{
    /// <summary>
    /// La iglesia de San Francisco Javier y la plaza de San Jorge en Z01 (lógica pura, sin Unity). El modelo vive en su
    /// propio sistema (x este, y norte, fachada hacia -y, terraza en cota 0); un giro y un desplazamiento lo llevan a
    /// las coordenadas locales de Z01. Decide qué volúmenes del LiDAR quedan bajo la iglesia o su plaza (se quitan) y qué
    /// celdas de 1 m se pavimentan.
    /// </summary>
    public sealed class SanJorgeArea
    {
        private readonly double[] _rects; // x0, x1, y0, y1 por rectángulo, en el sistema del modelo
        private readonly bool[,] _pave;   // [y, x]
        private readonly double _cos, _sin;

        public double LocalX { get; }
        public double LocalZ { get; }

        /// <summary>Giro del modelo como lo pide Unity: <c>Quaternion.Euler(0, YawDegrees, 0)</c>.</summary>
        public double YawDegrees { get; }

        public double PaveCell { get; }
        public int PaveX0 { get; }
        public int PaveY0 { get; }
        public int PaveWidth => _pave.GetLength(1);
        public int PaveHeight => _pave.GetLength(0);

        public SanJorgeArea(double localX, double localZ, double yawDegrees, double[] rects, double paveCell, int paveX0, int paveY0, bool[,] pave)
        {
            if (rects == null || rects.Length % 4 != 0) throw new ArgumentException("Los rectángulos van de cuatro en cuatro.", nameof(rects));
            LocalX = localX;
            LocalZ = localZ;
            YawDegrees = yawDegrees;
            _rects = rects;
            PaveCell = paveCell;
            PaveX0 = paveX0;
            PaveY0 = paveY0;
            _pave = pave ?? new bool[0, 0];
            double theta = -yawDegrees * Math.PI / 180.0; // Unity gira en sentido horario; el modelo, antihorario
            _cos = Math.Cos(theta);
            _sin = Math.Sin(theta);
        }

        /// <summary>Punto del modelo (x este, y norte) a coordenadas locales de Z01 (x este, z norte).</summary>
        public Vec2 ToLocal(double modelX, double modelY) =>
            new Vec2(LocalX + _cos * modelX - _sin * modelY, LocalZ + _sin * modelX + _cos * modelY);

        /// <summary>Lo contrario: coordenadas locales de Z01 a las del modelo (Z guarda la y del modelo).</summary>
        public Vec2 ToModel(double x, double z)
        {
            double dx = x - LocalX, dz = z - LocalZ;
            return new Vec2(_cos * dx + _sin * dz, -_sin * dx + _cos * dz);
        }

        /// <summary>¿Cae el punto (en Z01) dentro de la planta de la iglesia, la terraza o las escaleras?</summary>
        public bool InRects(double x, double z)
        {
            Vec2 m = ToModel(x, z);
            for (int i = 0; i < _rects.Length; i += 4)
                if (m.X >= _rects[i] && m.X <= _rects[i + 1] && m.Z >= _rects[i + 2] && m.Z <= _rects[i + 3]) return true;
            return false;
        }

        public bool IsPaved(int ix, int iy) => ix >= 0 && iy >= 0 && iy < PaveHeight && ix < PaveWidth && _pave[iy, ix];

        /// <summary>¿Cae el punto (en Z01) sobre una celda pavimentada?</summary>
        public bool InPavement(double x, double z)
        {
            Vec2 m = ToModel(x, z);
            return IsPaved((int)Math.Floor((m.X - PaveX0) / PaveCell), (int)Math.Floor((m.Z - PaveY0) / PaveCell));
        }

        /// <summary>El volumen de LiDAR cuyo centro cae aquí desaparece: ahí va la iglesia o la plaza.</summary>
        public bool Contains(double x, double z) => InRects(x, z) || InPavement(x, z);

        public int PavedCellCount
        {
            get
            {
                int n = 0;
                foreach (bool b in _pave) if (b) n++;
                return n;
            }
        }

        /// <summary>Celdas pavimentadas como (columna, fila) de la rejilla del pavimento.</summary>
        public IEnumerable<KeyValuePair<int, int>> PavedCells()
        {
            for (int iy = 0; iy < PaveHeight; iy++)
                for (int ix = 0; ix < PaveWidth; ix++)
                    if (_pave[iy, ix]) yield return new KeyValuePair<int, int>(ix, iy);
        }
    }
}

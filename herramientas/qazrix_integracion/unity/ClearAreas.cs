using System;
using System.Collections.Generic;
using Qazrix.Simulation.World;
using UnityEngine;

namespace Qazrix.World
{
    /// <summary>Datos de <c>z01_santa_maria.json</c> (los escribe <c>Tools/Art/santa_maria/make_santa_maria.py</c>).</summary>
    [Serializable]
    public sealed class ModelFootprintData
    {
        [Serializable] public sealed class PolygonData { public string name; public double[] points; }

        public double localX, localZ, baseY, yawDegrees;
        public PolygonData[] polygons;

        public static ModelFootprintData Parse(string json)
        {
            var data = JsonUtility.FromJson<ModelFootprintData>(json);
            if (data == null || data.polygons == null || data.polygons.Length == 0)
                throw new InvalidOperationException("La planta del modelo está vacía o incompleta.");
            return data;
        }

        public FootprintArea ToArea()
        {
            var list = new List<double[]>();
            foreach (PolygonData p in polygons) list.Add(p.points);
            return new FootprintArea(localX, localZ, yawDegrees, list);
        }
    }

    /// <summary>Solares que se despejan de volúmenes del LiDAR porque ahí va un modelo propio (San Jorge, Santa María).</summary>
    public static class ClearAreas
    {
        /// <summary>El JSON puede ser el de San Jorge (rectángulos y pavimento) o el de una planta poligonal.</summary>
        public static Func<double, double, bool> Parse(string json)
        {
            if (json.Contains("\"polygons\""))
            {
                FootprintArea footprint = ModelFootprintData.Parse(json).ToArea();
                return footprint.Contains;
            }
            SanJorgeArea area = SanJorgeData.Parse(json).ToArea();
            return area.Contains;
        }
    }
}

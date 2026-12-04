using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Qazrix.Simulation.World;
using Qazrix.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Qazrix.EditorTools
{
    /// <summary>
    /// Informe de los volúmenes del LiDAR que siguen en pie sobre el solar de San Jorge o de Santa María: para cada volumen que se
    /// levanta, cuántos metros cuadrados suyos caen bajo la planta del modelo propio (muestreo de 1 m).
    /// </summary>
    public static class ClearAreaReport
    {
        public const string OutputPath = "Reports/QA/clear_area_report.txt";

        /// <summary>-executeMethod Qazrix.EditorTools.ClearAreaReport.RunBatch (sin -nographics no hace falta)</summary>
        public static void RunBatch()
        {
            int code = 0;
            try
            {
                EditorSceneManager.OpenScene(Z01GeoBuilder.ScenePath, OpenSceneMode.Single);
                CityBlocks city = UnityEngine.Object.FindFirstObjectByType<CityBlocks>(FindObjectsInactive.Include);
                if (city.Parts == null) city.Build();
                File.WriteAllText(OutputPath, Report(city));
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                code = 1;
            }
            EditorApplication.Exit(code);
        }

        private static string Report(CityBlocks city)
        {
            var sj = SanJorgeData.Parse(File.ReadAllText(SanJorgeBuilder.DataPath)).ToArea();
            FootprintArea sm = ModelFootprintData.Parse(File.ReadAllText(SantaMariaBuilder.DataPath)).ToArea();
            var sb = new StringBuilder();
            sb.AppendLine($"Volúmenes del LiDAR: {city.Parts.Count}; retirados por centro: {city.ExcludedPartCount}");
            var removed = new HashSet<BuildingPart>();
            foreach (BuildingPart p in city.Parts)
                if (sj.Contains(p.Centre.X, p.Centre.Z) || sm.Contains(p.Centre.X, p.Centre.Z)) removed.Add(p);

            foreach ((string name, Func<double, double, bool> inside) in new (string, Func<double, double, bool>)[]
                     { ("San Jorge (rectángulos de la iglesia, terraza y escaleras)", sj.InRects), ("San Jorge (pavimento)", sj.InPavement), ("Santa María (planta)", sm.Contains) })
            {
                sb.AppendLine().AppendLine($"== {name}");
                foreach (BuildingPart p in city.Parts.Where(p => !removed.Contains(p)))
                {
                    (double area, double covered) = Overlap(p, inside);
                    if (covered < 4) continue;
                    sb.AppendLine($"  edificio #{city.Parts.IndexOf(p)}: tejado a {p.RoofHeight:0.0} m, centro ({p.Centre.X:0},{p.Centre.Z:0}), " +
                                  $"{area:0} m² de los que {covered:0} m² ({100 * covered / Math.Max(area, 1):0} %) caen bajo la planta");
                }
            }
            return sb.ToString();
        }

        /// <summary>Superficie del contorno exterior del volumen y la parte que cae bajo el solar (puntos de 1 m).</summary>
        private static (double area, double covered) Overlap(BuildingPart part, Func<double, double, bool> inside)
        {
            Vec2[] loop = part.Loops[0];
            double minX = loop.Min(v => v.X), maxX = loop.Max(v => v.X), minZ = loop.Min(v => v.Z), maxZ = loop.Max(v => v.Z);
            double area = 0, covered = 0;
            for (double z = minZ + 0.5; z < maxZ; z += 1.0)
                for (double x = minX + 0.5; x < maxX; x += 1.0)
                {
                    if (!PointInLoop(loop, x, z)) continue;
                    area++;
                    if (inside(x, z)) covered++;
                }
            return (area, covered);
        }

        private static bool PointInLoop(Vec2[] loop, double x, double z)
        {
            bool inside = false;
            for (int i = 0, j = loop.Length - 1; i < loop.Length; j = i++)
                if ((loop[i].Z > z) != (loop[j].Z > z) && x < (loop[j].X - loop[i].X) * (z - loop[i].Z) / (loop[j].Z - loop[i].Z) + loop[i].X)
                    inside = !inside;
            return inside;
        }
    }
}

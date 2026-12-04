using System;
using System.Linq;
using Qazrix.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Qazrix.EditorTools
{
    /// <summary>Capturas de la iglesia y la plaza de San Jorge en Z01, desde los cuatro puntos cardinales y a pie de plaza.</summary>
    public static class SanJorgeViews
    {
        private static readonly (string Name, Vector3 Dir)[] Sides =
        {
            ("norte", new Vector3(0f, 0f, 1f)), ("este", new Vector3(1f, 0f, 0f)),
            ("sur", new Vector3(0f, 0f, -1f)), ("oeste", new Vector3(-1f, 0f, 0f))
        };

        /// <summary>-executeMethod Qazrix.EditorTools.SanJorgeViews.CaptureSantaMariaBatch (sin -nographics)</summary>
        public static void CaptureSantaMariaBatch()
        {
            int code = 0;
            try
            {
                EditorSceneManager.OpenScene(Z01GeoBuilder.ScenePath, OpenSceneMode.Single);
                Transform church = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None)
                    .First(t => t.parent == null && t.name == SantaMariaBuilder.RootName);
                Vector3 focus = church.TransformPoint(new Vector3(28f, 12f, -2f)); // el centro de la nave, en el sistema de la maqueta
                foreach ((string name, Vector3 dir) in Sides)
                    PrototypePreview.Capture($"Reports/QA/santa_maria_{name}.png", focus + dir * 48f + Vector3.up * 24f, focus, 4000f);
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                code = 1;
            }
            EditorApplication.Exit(code);
        }

        /// <summary>-executeMethod Qazrix.EditorTools.SanJorgeViews.CaptureBatch (sin -nographics)</summary>
        public static void CaptureBatch()
        {
            int code = 0;
            try
            {
                EditorSceneManager.OpenScene(Z01GeoBuilder.ScenePath, OpenSceneMode.Single);
                Transform church = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None)
                    .First(t => t.parent == null && t.name == SanJorgeBuilder.RootName);
                // Entre la fachada y la plaza: 14 m delante de la fachada (el modelo mira a -Z) y 7 m sobre la terraza.
                Vector3 focus = church.TransformPoint(new Vector3(0f, 7f, -14f));
                foreach ((string name, Vector3 dir) in Sides)
                    PrototypePreview.Capture($"Reports/QA/san_jorge_{name}.png", focus + dir * 48f + Vector3.up * 26f, focus, 4000f);

                // A pie de plaza, mirando a la fachada, y desde la terraza hacia la plaza.
                Vector3 front = church.TransformPoint(new Vector3(0f, 0f, -34f));
                PrototypePreview.Capture("Reports/QA/san_jorge_fachada.png", front + Vector3.up * 1.7f, church.TransformPoint(new Vector3(0f, 9f, 0f)), 4000f);
                PrototypePreview.Capture("Reports/QA/san_jorge_desde_terraza.png", church.TransformPoint(new Vector3(0f, 1.7f, -6f)),
                    church.TransformPoint(new Vector3(0f, -3f, -40f)), 4000f);
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                code = 1;
            }
            EditorApplication.Exit(code);
        }
    }
}

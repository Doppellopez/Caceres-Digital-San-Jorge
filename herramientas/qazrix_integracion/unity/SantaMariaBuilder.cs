using System;
using System.IO;
using System.Linq;
using Qazrix.Simulation.World;
using Qazrix.World;
using UnityEditor;
using UnityEngine;

namespace Qazrix.EditorTools
{
    /// <summary>
    /// Concatedral de Santa María (modelo de Design/Caceres_Digital_Santa_Maria) en Z01. El FBX, las texturas y
    /// <c>materiales.json</c> los genera <c>Tools/Art/santa_maria/make_santa_maria.py</c>; aquí se crean los materiales, el prefab
    /// con colisionadores y se coloca en la escena en lugar del volumen del LiDAR (<see cref="CityBlocks.SetClearAreas"/>).
    /// </summary>
    public static class SantaMariaBuilder
    {
        public const string Folder = "Assets/_Qazrix/Art/Environment/SantaMaria";
        public const string ModelPath = Folder + "/SantaMaria.fbx";
        public const string TextureFolder = Folder + "/Textures";
        public const string MaterialFolder = Folder + "/Materials";
        public const string MaterialsJsonPath = Folder + "/materiales.json";
        public const string PrefabPath = Folder + "/SantaMaria.prefab";
        public const string DataPath = "Assets/_Qazrix/Data/Zones/Z01/z01_santa_maria.json";
        public const string RootName = "Santa_Maria";

        [Serializable]
        private sealed class MaterialEntry
        {
            public string nombre;
            public float[] color;
            public float rugosidad, metalico;
            public string texturaColor, texturaNormal;
            public bool sinRepetir;
        }

        [Serializable]
        private sealed class MaterialList
        {
            public MaterialEntry[] materiales;
        }

        [MenuItem("Qazrix/Arte/Crear prefab de Santa María", priority = 62)]
        public static void BuildFromMenu()
        {
            EnsurePrefab();
            AssetDatabase.SaveAssets();
        }

        /// <summary>-executeMethod Qazrix.EditorTools.SantaMariaBuilder.BuildBatch</summary>
        public static void BuildBatch()
        {
            int code = 0;
            try
            {
                EnsurePrefab();
                AssetDatabase.SaveAssets();
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                code = 1;
            }
            EditorApplication.Exit(code);
        }

        private static Material EnsureMaterial(MaterialEntry e)
        {
            // El color de Blender es lineal: el selector de Unity lo pide en gamma.
            Color color = new Color(e.color[0], e.color[1], e.color[2]).gamma;
            Material material = PrototypeSceneBuilder.GetOrCreateMaterial(e.nombre, string.IsNullOrEmpty(e.texturaColor) ? color : Color.white, MaterialFolder);

            if (!string.IsNullOrEmpty(e.texturaColor))
            {
                var tex = ImportTexture(e.texturaColor, false, e.sinRepetir);
                foreach (string property in new[] { "_BaseMap", "_MainTex" })
                    if (material.HasProperty(property)) material.SetTexture(property, tex);
            }
            if (!string.IsNullOrEmpty(e.texturaNormal))
            {
                var normal = ImportTexture(e.texturaNormal, true, e.sinRepetir);
                if (material.HasProperty("_BumpMap"))
                {
                    material.SetTexture("_BumpMap", normal);
                    material.EnableKeyword("_NORMALMAP");
                }
            }
            if (material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness", Mathf.Clamp01(1f - e.rugosidad));
            if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", e.metalico);
            EditorUtility.SetDirty(material);
            return material;
        }

        private static Texture2D ImportTexture(string file, bool normal, bool clamp)
        {
            string path = $"{TextureFolder}/{file}";
            if (!File.Exists(path)) throw new FileNotFoundException($"Falta {path}: ejecuta Tools/Art/santa_maria/make_santa_maria.py.");
            AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            TextureImporterType type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            TextureWrapMode wrap = clamp ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            if (importer.textureType != type || importer.wrapMode != wrap || importer.maxTextureSize < 4096)
            {
                importer.textureType = type;
                importer.wrapMode = wrap;
                importer.maxTextureSize = 4096; // el despiece de la sillería y la teja se ve con 4k
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        public static GameObject EnsurePrefab()
        {
            if (!File.Exists(ModelPath)) throw new FileNotFoundException($"Falta {ModelPath}: ejecuta Tools/Art/santa_maria/make_santa_maria.py.");
            var list = JsonUtility.FromJson<MaterialList>(File.ReadAllText(MaterialsJsonPath));
            AssetDatabase.ImportAsset(ModelPath);

            var importer = (ModelImporter)AssetImporter.GetAtPath(ModelPath);
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.isReadable = false;
            foreach (MaterialEntry e in list.materiales)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), e.nombre), EnsureMaterial(e));
            importer.SaveAndReimport();

            var root = new GameObject(RootName);
            try
            {
                var model = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath));
                PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                while (model.transform.childCount > 0) model.transform.GetChild(0).SetParent(root.transform, false);
                UnityEngine.Object.DestroyImmediate(model);

                int colliders = 0;
                foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>())
                {
                    filter.gameObject.isStatic = true;
                    string name = filter.gameObject.name;
                    // Sin colisionador: gárgolas y cristaleras (pequeñas o decorativas); lo demás sí, para andar y trepar.
                    if (name.Contains("gargola") || name.Contains("vidrio") || name.Contains("cristal")) continue;
                    filter.gameObject.AddComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
                    colliders++;
                }
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                Debug.Log($"[Qazrix] Prefab de Santa María: {root.GetComponentsInChildren<MeshFilter>().Length} piezas, {colliders} colisionadores · {PrefabPath}");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
            return AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        }

        /// <summary>Coloca la iglesia en la escena abierta bajo «Santa_Maria» (que se sustituye) y registra la diferencia con el terreno.</summary>
        public static GameObject Place(CityBlocks city, Terrain terrain)
        {
            var data = AssetDatabase.LoadAssetAtPath<TextAsset>(DataPath);
            if (data == null) throw new FileNotFoundException($"Faltan los datos de Santa María ({DataPath}): ejecuta Tools/Art/santa_maria/make_santa_maria.py.");
            ModelFootprintData d = ModelFootprintData.Parse(data.text);
            GameObject prefab = EnsurePrefab();

            foreach (GameObject old in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsSortMode.None)
                         .Where(t => t.parent == null && t.name == RootName).Select(t => t.gameObject).ToArray())
                UnityEngine.Object.DestroyImmediate(old);

            var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            instance.name = RootName;
            instance.transform.SetPositionAndRotation(new Vector3((float)d.localX, (float)d.baseY, (float)d.localZ),
                Quaternion.Euler(0f, (float)d.yawDegrees, 0f));
            Debug.Log($"[Qazrix] Santa María colocada en ({d.localX:0.0}, {d.baseY:0.0}, {d.localZ:0.0}); " +
                      $"{city.ExcludedPartCount} volúmenes del LiDAR retirados en total (con San Jorge)");
            return instance;
        }
    }
}

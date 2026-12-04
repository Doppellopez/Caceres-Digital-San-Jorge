using System.Collections.Generic;
using Qazrix.Simulation.World;
using UnityEngine;

namespace Qazrix.World
{
    /// <summary>
    /// Pavimento de granito de la plaza de San Jorge: una malla de celdas de 1 m, a 3 cm sobre el terreno de Z01, que se
    /// genera al cargar y no se guarda en la escena (como <see cref="CityBlocks"/>). Visual: sin colisionador, el suelo
    /// es el del terreno.
    /// </summary>
    public sealed class SanJorgePlaza : MonoBehaviour
    {
        [SerializeField] private TextAsset data;
        [SerializeField] private Terrain terrain;
        [SerializeField] private Material material;
        [SerializeField] private float lift = 0.03f;
        [SerializeField] private float textureMeters = 3f;

        private Mesh _mesh;
        private GameObject _holder;

        public int CellCount { get; private set; }
        public int TriangleCount { get; private set; }

        public void Configure(TextAsset sanJorgeData, Terrain ground, Material paving)
        {
            data = sanJorgeData;
            terrain = ground;
            material = paving;
        }

        private void OnEnable()
        {
            if (data != null && terrain != null && _mesh == null) Build();
        }

        private void OnDisable()
        {
            Clear();
        }

        public void Build()
        {
            Clear();
            SanJorgeArea area = SanJorgeData.Parse(data.text).ToArea();
            var vertices = new List<Vector3>();
            var uvs = new List<Vector2>();
            var triangles = new List<int>();
            float baseY = terrain.transform.position.y + lift;
            float c = (float)area.PaveCell;
            foreach (KeyValuePair<int, int> cell in area.PavedCells())
            {
                double mx = area.PaveX0 + cell.Key * area.PaveCell, my = area.PaveY0 + cell.Value * area.PaveCell;
                int first = vertices.Count;
                foreach (Vector2 corner in new[] { new Vector2(0, 0), new Vector2(0, c), new Vector2(c, c), new Vector2(c, 0) })
                {
                    Vec2 p = area.ToLocal(mx + corner.x, my + corner.y);
                    float x = (float)p.X, z = (float)p.Z;
                    vertices.Add(new Vector3(x, terrain.SampleHeight(new Vector3(x, 0f, z)) + baseY, z));
                    uvs.Add(new Vector2((float)(mx + corner.x) / textureMeters, (float)(my + corner.y) / textureMeters));
                }
                triangles.AddRange(new[] { first, first + 1, first + 2, first, first + 2, first + 3 });
            }

            _mesh = new Mesh { name = "SanJorge_Pavimento", hideFlags = HideFlags.DontSave };
            if (vertices.Count > 65000) _mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            _mesh.SetVertices(vertices);
            _mesh.SetUVs(0, uvs);
            _mesh.SetTriangles(triangles, 0);
            _mesh.RecalculateNormals();
            _mesh.RecalculateBounds();

            _holder = new GameObject("Pavimento") { hideFlags = HideFlags.DontSave, isStatic = true };
            _holder.transform.SetParent(transform, false);
            _holder.AddComponent<MeshFilter>().sharedMesh = _mesh;
            _holder.AddComponent<MeshRenderer>().sharedMaterial = material;
            CellCount = triangles.Count / 6;
            TriangleCount = triangles.Count / 3;
        }

        private void Clear()
        {
            if (_holder != null) DestroyImmediate(_holder);
            if (_mesh != null) DestroyImmediate(_mesh);
            _holder = null;
            _mesh = null;
            CellCount = 0;
            TriangleCount = 0;
        }
    }
}

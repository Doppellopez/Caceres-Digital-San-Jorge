using NUnit.Framework;
using Qazrix.Simulation.World;

namespace Qazrix.Tests
{
    /// <summary>Colocación de la iglesia y la plaza de San Jorge en Z01: giro, ida y vuelta y qué volúmenes se retiran.</summary>
    public sealed class SanJorgeAreaTests
    {
        private static SanJorgeArea Area()
        {
            var pave = new bool[4, 6];
            for (int y = 1; y < 3; y++)
                for (int x = 2; x < 5; x++) pave[y, x] = true; // celdas x 2..4, y 1..2
            return new SanJorgeArea(104.05, -91.24, -150.0, new[] { -11.5, 11.5, -1.0, 40.0 }, 1.0, -60, -75, pave);
        }

        [Test]
        public void FacadeLooksNorthNorthEast()
        {
            SanJorgeArea a = Area();
            // Diez metros delante de la fachada (-y del modelo): 5 m al este y 8,66 m al norte.
            Vec2 front = a.ToLocal(0, -10);
            Assert.AreEqual(104.05 + 5.0, front.X, 0.01);
            Assert.AreEqual(-91.24 + 8.66, front.Z, 0.01);
            // La nave (y del modelo > 0) se aleja hacia el suroeste.
            Vec2 back = a.ToLocal(0, 20);
            Assert.Less(back.X, 104.05);
            Assert.Less(back.Z, -91.24);
        }

        [Test]
        public void ModelAndLocalRoundTrip()
        {
            SanJorgeArea a = Area();
            Vec2 local = a.ToLocal(7.3, -12.1);
            Vec2 model = a.ToModel(local.X, local.Z);
            Assert.AreEqual(7.3, model.X, 1e-9);
            Assert.AreEqual(-12.1, model.Z, 1e-9);
        }

        [Test]
        public void ContainsOnlyChurchRectOrPavedCells()
        {
            SanJorgeArea a = Area();
            Vec2 inChurch = a.ToLocal(0, 20);
            Assert.IsTrue(a.Contains(inChurch.X, inChurch.Z));
            Vec2 farAway = a.ToLocal(80, 20);
            Assert.IsFalse(a.Contains(farAway.X, farAway.Z));
            // Celda pavimentada: columna 2 (x modelo -58..-57), fila 1 (y modelo -74..-73).
            Vec2 paved = a.ToLocal(-57.5, -73.5);
            Assert.IsTrue(a.InPavement(paved.X, paved.Z));
            Assert.IsTrue(a.Contains(paved.X, paved.Z));
            Vec2 unpaved = a.ToLocal(-59.5, -73.5);
            Assert.IsFalse(a.InPavement(unpaved.X, unpaved.Z));
        }

        [Test]
        public void PavedCellsMatchTheGrid()
        {
            SanJorgeArea a = Area();
            Assert.AreEqual(6, a.PavedCellCount);
            int n = 0;
            foreach (var cell in a.PavedCells())
            {
                Assert.IsTrue(a.IsPaved(cell.Key, cell.Value));
                n++;
            }
            Assert.AreEqual(6, n);
            Assert.IsFalse(a.IsPaved(-1, 0));
            Assert.IsFalse(a.IsPaved(99, 99));
        }
    }
}

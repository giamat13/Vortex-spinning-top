# Settings for any other printer (Prusa, Creality, Elegoo, Anycubic, Voron, ...)

Download the STL files (the whole top or the separate parts) and use these settings in your slicer.
The top must come out round and evenly heavy all around, so the settings matter more than the printer.

| Setting | Value | Why |
|---|---|---|
| Material | PLA | no metal parts |
| Nozzle | 0.4 mm | |
| Layer height | 0.28 mm (first layer 0.2) | gives the sharpest printed tip |
| Infill | 100 % | the spin time comes from the heavy rim |
| Infill pattern | Concentric (also for top and bottom surfaces) | round paths spread the mass evenly |
| Seam / Z seam | Random (Cura: Z seam alignment "Random") | a fixed seam puts the centre of mass off the axis |
| Supports | On, tree / organic, everywhere | under the disc and rim; the model stands on its grip, tip up |
| Brim | 5 mm, outer | the stem footprint is small |
| Speeds | outer wall 40, inner 60, infill 60 mm/s, first layer 25 | slow is cleaner; time does not matter |
| Accelerations | about 1000 to 1500 mm/s² | gentle |
| Orientation | as in the file: stem on the bed, tip up | |
| Cooling | full fan; 205 C for the top 4 mm; print the thin pillar too (one wall, 2 mm/s) | a clean tip |

Per slicer:

- **PrusaSlicer / OrcaSlicer:** open `Vortex_V2_parts_all.stl` (or the 3MF), set the values above. Orca reads the Bambu 3MF settings too.
- **Cura:** Infill pattern "Concentric", Z seam alignment "Random", Supports "Tree", Build plate adhesion "Brim" 5 mm.
- **Colour (several parts):** load the separate STL files (`stem`, `disc`, `rim`, plus `letters` in the dreidel version) as one object, then give each part its own filament.

Check after printing: the stem is straight, the tip is a small round bump, and the top spins without a wobble. Each print differs a little, so spin it a few times. The real V2 print spun 2:31 on smooth marble.

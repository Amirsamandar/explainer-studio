# How Magnets Learned to Remember

11½ minutes, 11 scenes: Ising model, energy landscapes, Hopfield networks, Hebb's rule, capacity, modern Hopfield networks, attention. The finished video is under [Releases](https://github.com/Amirsamandar/explainer-studio/releases).

```bash
explainer check  --project examples/magnets-to-attention
explainer render --project examples/magnets-to-attention
```

The experiments are computed on first use and cached in `build/sim`: a 128x128 Ising lattice warmed through its transition, recall from 30% damage, a 2,000-unit capacity curve, and 400 memories in 1,024 pixels. The full build takes about 15 to 20 minutes on two cores, most of it speech on the first run and the one 3D scene.

# Data

Raw files are not in this repository. They belong in `data/raw/`.

1. Download `CMAPSSData.zip` (12 MB) from the [NASA Open Data Portal](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data), or directly:

   ```bash
   curl -fL --retry 5 -o data/raw/CMAPSSData.zip --create-dirs https://data.nasa.gov/docs/legacy/CMAPSSData.zip
   ```

2. Unpack it:

   ```bash
   unzip -o data/raw/CMAPSSData.zip -d data/raw
   ```

3. Check the files are the ones used here:

   ```bash
   (cd data/raw && shasum -a 256 -c ../checksums.sha256)
   ```

The project uses `train_`, `test_` and `RUL_` files for FD001 and FD002. The server can be slow; retrying works.

Source: A. Saxena, K. Goebel, D. Simon and N. Eklund, "Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation", PHM08, 2008.

use rand::rngs::StdRng;
use rand::SeedableRng;
use rand_distr::{Distribution, Normal};

const MAX_INT16_VALUE: usize = 0xFFFF;

#[inline(always)]
fn sample_gauss(rng: &mut StdRng, sigma: f64) -> f64 {
    if sigma == 0.0 || !sigma.is_finite() {
        return 0.0;
    }
    Normal::new(0.0, sigma.abs())
        .map(|dist| dist.sample(rng))
        .unwrap_or(0.0)
}

#[inline(always)]
fn set_bit(buf: &mut [u8], row_bytes: usize, x: usize, y: usize) {
    buf[y * row_bytes + (x >> 3)] |= 0x80u8 >> (x & 7);
}

/// Extract 4-connected strokes from a Pillow mode-"1" (MSB-first bit-packed)
/// page bitmap within `bbox`, apply per-stroke Gaussian translation and
/// rotation around each stroke's bounding-box center, and return the resulting
/// mode-"1" bit-packed mask of size `(width, height)`.
pub fn perturb_page_core(
    bitmap: &[u8],
    width: usize,
    height: usize,
    bbox: (usize, usize, usize, usize),
    sigma_x: f64,
    sigma_y: f64,
    sigma_theta: f64,
    seed: Option<u64>,
) -> Result<Vec<u8>, String> {
    let (left, upper, right, lower) = bbox;
    if right >= MAX_INT16_VALUE || lower >= MAX_INT16_VALUE {
        return Err(format!(
            "the width or height of backgrounds can not exceed {}",
            MAX_INT16_VALUE - 1
        ));
    }
    if left > right || upper > lower || right > width || lower > height {
        return Err(format!(
            "invalid bbox {:?} for image size ({}, {})",
            bbox, width, height
        ));
    }

    let row_bytes = (width + 7) >> 3;
    let expected_len = row_bytes
        .checked_mul(height)
        .ok_or_else(|| "image buffer size overflow".to_string())?;
    if bitmap.len() < expected_len {
        return Err(format!(
            "bitmap buffer too short: got {}, expected at least {}",
            bitmap.len(),
            expected_len
        ));
    }

    let mut out = vec![0u8; expected_len];
    if left == right || upper == lower {
        return Ok(out);
    }

    let mut visited = vec![0u8; expected_len];
    let mut stack: Vec<(u16, u16)> = Vec::with_capacity(256);
    let mut stroke: Vec<(u16, u16)> = Vec::with_capacity(256);
    let mut rng = match seed {
        Some(s) => StdRng::seed_from_u64(s),
        None => StdRng::from_entropy(),
    };

    for y in upper..lower {
        let row_off = y * row_bytes;
        let mut x = left;
        while x < right {
            // Fast-skip 8 pixels at a time when byte-aligned and all bits are empty or visited.
            if (x & 7) == 0 && x + 8 <= right {
                let byte_idx = row_off + (x >> 3);
                if (bitmap[byte_idx] & !visited[byte_idx]) == 0 {
                    x += 8;
                    continue;
                }
            }

            let byte_idx = row_off + (x >> 3);
            let bit_mask = 0x80u8 >> (x & 7);
            if (bitmap[byte_idx] & bit_mask) != 0 && (visited[byte_idx] & bit_mask) == 0 {
                visited[byte_idx] |= bit_mask;
                stack.clear();
                stroke.clear();
                stack.push((x as u16, y as u16));

                let mut min_x = x;
                let mut max_x = x;
                let mut min_y = y;
                let mut max_y = y;

                // Iterative 4-connected DFS matching handright/_core.py::_extract_stroke
                while let Some((cx_u16, cy_u16)) = stack.pop() {
                    let px = cx_u16 as usize;
                    let py = cy_u16 as usize;
                    stroke.push((cx_u16, cy_u16));

                    if px < min_x {
                        min_x = px;
                    }
                    if px > max_x {
                        max_x = px;
                    }
                    if py < min_y {
                        min_y = py;
                    }
                    if py > max_y {
                        max_y = py;
                    }

                    // Up: (px, py - 1)
                    if py > upper {
                        let ny = py - 1;
                        let n_idx = ny * row_bytes + (px >> 3);
                        let n_mask = 0x80u8 >> (px & 7);
                        if (bitmap[n_idx] & n_mask) != 0 && (visited[n_idx] & n_mask) == 0 {
                            visited[n_idx] |= n_mask;
                            stack.push((px as u16, ny as u16));
                        }
                    }
                    // Down: (px, py + 1)
                    if py + 1 < lower {
                        let ny = py + 1;
                        let n_idx = ny * row_bytes + (px >> 3);
                        let n_mask = 0x80u8 >> (px & 7);
                        if (bitmap[n_idx] & n_mask) != 0 && (visited[n_idx] & n_mask) == 0 {
                            visited[n_idx] |= n_mask;
                            stack.push((px as u16, ny as u16));
                        }
                    }
                    // Left: (px - 1, py)
                    if px > left {
                        let nx = px - 1;
                        let n_idx = py * row_bytes + (nx >> 3);
                        let n_mask = 0x80u8 >> (nx & 7);
                        if (bitmap[n_idx] & n_mask) != 0 && (visited[n_idx] & n_mask) == 0 {
                            visited[n_idx] |= n_mask;
                            stack.push((nx as u16, py as u16));
                        }
                    }
                    // Right: (px + 1, py)
                    if px + 1 < right {
                        let nx = px + 1;
                        let n_idx = py * row_bytes + (nx >> 3);
                        let n_mask = 0x80u8 >> (nx & 7);
                        if (bitmap[n_idx] & n_mask) != 0 && (visited[n_idx] & n_mask) == 0 {
                            visited[n_idx] |= n_mask;
                            stack.push((nx as u16, py as u16));
                        }
                    }
                }

                // Draw perturbed stroke directly into output 1-bit mask
                let center_x = (min_x + max_x) as f64 * 0.5;
                let center_y = (min_y + max_y) as f64 * 0.5;
                let dx = sample_gauss(&mut rng, sigma_x);
                let dy = sample_gauss(&mut rng, sigma_y);
                let theta = sample_gauss(&mut rng, sigma_theta);

                if theta == 0.0 {
                    for &(sx_u16, sy_u16) in &stroke {
                        let nx = (sx_u16 as f64 + dx).round_ties_even() as isize;
                        let ny = (sy_u16 as f64 + dy).round_ties_even() as isize;
                        if nx >= 0 && (nx as usize) < width && ny >= 0 && (ny as usize) < height {
                            set_bit(&mut out, row_bytes, nx as usize, ny as usize);
                        }
                    }
                } else {
                    let cos_t = theta.cos();
                    let sin_t = theta.sin();
                    let base_x = center_x + dx;
                    let base_y = center_y + dy;
                    for &(sx_u16, sy_u16) in &stroke {
                        let ox = sx_u16 as f64 - center_x;
                        let oy = sy_u16 as f64 - center_y;
                        let nx = (ox * cos_t + oy * sin_t + base_x).round_ties_even() as isize;
                        let ny = (oy * cos_t - ox * sin_t + base_y).round_ties_even() as isize;
                        if nx >= 0 && (nx as usize) < width && ny >= 0 && (ny as usize) < height {
                            set_bit(&mut out, row_bytes, nx as usize, ny as usize);
                        }
                    }
                }
            }
            x += 1;
        }
    }

    Ok(out)
}

#[cfg(feature = "python")]
mod py_bindings {
    use super::*;
    use pyo3::exceptions::PyValueError;
    use pyo3::prelude::*;
    use pyo3::types::PyBytes;
    use rayon::prelude::*;

    type PageTask = (
        Vec<u8>,
        usize,
        usize,
        (usize, usize, usize, usize),
        f64,
        f64,
        f64,
        Option<u64>,
    );

    #[pyfunction]
    #[allow(clippy::too_many_arguments)]
    fn perturb_page_mask<'py>(
        py: Python<'py>,
        bitmap: &[u8],
        width: usize,
        height: usize,
        bbox: (usize, usize, usize, usize),
        sigma_x: f64,
        sigma_y: f64,
        sigma_theta: f64,
        seed: Option<u64>,
    ) -> PyResult<Bound<'py, PyBytes>> {
        let out = py
            .allow_threads(|| {
                perturb_page_core(
                    bitmap,
                    width,
                    height,
                    bbox,
                    sigma_x,
                    sigma_y,
                    sigma_theta,
                    seed,
                )
            })
            .map_err(PyValueError::new_err)?;
        Ok(PyBytes::new(py, &out))
    }

    #[pyfunction]
    fn perturb_pages_batch<'py>(
        py: Python<'py>,
        tasks: Vec<PageTask>,
    ) -> PyResult<Vec<Bound<'py, PyBytes>>> {
        let results: Result<Vec<Vec<u8>>, String> = py.allow_threads(|| {
            tasks
                .par_iter()
                .map(|(bitmap, width, height, bbox, sx, sy, st, seed)| {
                    perturb_page_core(bitmap, *width, *height, *bbox, *sx, *sy, *st, *seed)
                })
                .collect()
        });
        let buffers = results.map_err(PyValueError::new_err)?;
        Ok(buffers.into_iter().map(|b| PyBytes::new(py, &b)).collect())
    }

    #[pymodule]
    fn handright_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_function(wrap_pyfunction!(perturb_page_mask, m)?)?;
        m.add_function(wrap_pyfunction!(perturb_pages_batch, m)?)?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn make_bitmap(width: usize, height: usize, pixels: &[(usize, usize)]) -> Vec<u8> {
        let row_bytes = (width + 7) >> 3;
        let mut buf = vec![0u8; row_bytes * height];
        for &(x, y) in pixels {
            set_bit(&mut buf, row_bytes, x, y);
        }
        buf
    }

    #[test]
    fn test_zero_perturbation_is_identity() {
        let w = 25;
        let h = 16;
        let pixels = vec![(0, 0), (1, 0), (1, 1), (8, 5), (9, 5), (24, 15)];
        let bmp = make_bitmap(w, h, &pixels);
        let out = perturb_page_core(&bmp, w, h, (0, 0, w, h), 0.0, 0.0, 0.0, Some(42)).unwrap();
        assert_eq!(bmp, out);
    }

    #[test]
    fn test_seed_reproducibility_and_entropy() {
        let w = 64;
        let h = 64;
        let mut pixels = Vec::new();
        for x in 10..20 {
            pixels.push((x, 20));
        }
        for y in 30..45 {
            pixels.push((32, y));
        }
        let bmp = make_bitmap(w, h, &pixels);
        let out1 = perturb_page_core(&bmp, w, h, (10, 20, 33, 45), 2.5, 2.5, 0.08, Some(12345)).unwrap();
        let out2 = perturb_page_core(&bmp, w, h, (10, 20, 33, 45), 2.5, 2.5, 0.08, Some(12345)).unwrap();
        assert_eq!(out1, out2);

        let out3 = perturb_page_core(&bmp, w, h, (10, 20, 33, 45), 2.5, 2.5, 0.08, Some(99999)).unwrap();
        assert_ne!(out1, out3);
    }

    #[test]
    fn test_large_connected_component_no_stack_overflow() {
        let w = 300;
        let h = 300;
        let mut pixels = Vec::with_capacity(w * h);
        for y in 20..280 {
            for x in 20..280 {
                pixels.push((x, y));
            }
        }
        let bmp = make_bitmap(w, h, &pixels);
        let out = perturb_page_core(&bmp, w, h, (20, 20, 280, 280), 1.5, 1.5, 0.05, Some(7)).unwrap();
        assert!(out.iter().any(|&b| b != 0));
    }

    #[test]
    fn test_boundary_validation() {
        let bmp = vec![0u8; 4];
        assert!(perturb_page_core(&bmp, 16, 2, (0, 0, 65535, 2), 0.0, 0.0, 0.0, Some(1)).is_err());
        assert!(perturb_page_core(&bmp, 32, 2, (0, 0, 32, 2), 0.0, 0.0, 0.0, Some(1)).is_err());
    }
}

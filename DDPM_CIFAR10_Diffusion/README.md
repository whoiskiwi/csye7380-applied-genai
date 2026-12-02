# DDPM from scratch on CIFAR-10 automobiles

1. Run the latent diffusion (Stable Diffusion) notebook from class.
2. Complete the DDPM notebook, train it on one CIFAR-10 class (automobile), and generate new images from random noise.

![64 generated automobiles](figures/cifar_generated_64.png)

## Files

| File | Contents |
|---|---|
| `cpsc488_diffusion_hw3_completed.ipynb` | Completed DDPM notebook: forward process, training loop, reverse sampling, a sanity check on one cat image, and training on the CIFAR-10 automobile class |
| `Latent_Diffusion_Model_run.ipynb` | The class Stable Diffusion v1-4 notebook, run on Apple MPS |
| `figures/` | Result figures saved by the DDPM notebook |
| `ldm_*.png`, `steps2/` | Outputs of the latent diffusion notebook |
| `cat.jpg`, `dog.jpg` | Sample photos for the forward-process demo |

## Training setup

| Setting | Value |
|---|---|
| Data | CIFAR-10 automobile class, 5,000 images of 32 × 32, scaled to [-1, 1], random horizontal flip |
| Model | Notebook UNet, channels 32 → 64 → 128 → 256 → 512, 128-d sinusoidal time embedding, 15.8M parameters |
| Noise schedule | T = 1,000, linear β from 1e-4 to 0.02 |
| Loss | MSE between the added noise and the predicted noise, t uniform over 0 to 999 |
| Optimizer | Adam, learning rate 5e-4 with cosine decay to 1e-5, batch size 128 |
| Length | 300 epochs = 11,700 steps, gradient clipping at norm 1.0 |
| Sampling | EMA weights (decay 0.999), BatchNorm statistics re-estimated before sampling |
| Hardware | Apple M2 GPU (MPS), 83.5 minutes |

## Results

- Mean training loss fell from 0.674 in the first epoch to 0.039 in the last.
- Sampling 8 images with 1,000 reverse steps takes 16 s.
- Sanity check: trained on a single cat image, the model rebuilds it from pure noise (MSE 0.0015).
- Generated images are new, not copies: the L2 distance from each sample to its nearest training image is 21.2 to 27.5, against 39.4 between two random training images.

![Reverse diffusion from noise to a car](figures/cifar_denoising_trajectory.png)

## Not included

- `data/`: CIFAR-10 is downloaded by torchvision on the first run.
- `ddpm_cifar_automobile.pt` (121 MB, over GitHub's 100 MB file limit): re-created by running the DDPM notebook with `TRAIN_FROM_SCRATCH = True`.

## Running

```bash
pip install torch torchvision matplotlib tqdm pillow
pip install "huggingface-hub>=0.34,<1.0" diffusers transformers accelerate   # latent diffusion notebook only
```

Both notebooks pick the device in the order CUDA, MPS, CPU.

"""
DataCore – Team 2, Task 2.2: Python Random Generation

Requirements:
    pip install numpy matplotlib

Run:
    python random_generation.py

The program generates:
    1) Interarrival Times ~ Exponential(lambda)
    2) Service Times ~ Exponential(mu)

NumPy's exponential() function expects scale = mean = 1 / rate.
"""
import numpy as np
import matplotlib.pyplot as plt

# Rates are measured in requests per minute
LAMBDA = 4.0
MU = 6.0
NUMBER_OF_SAMPLES = 10_000
RANDOM_SEED = 42


def generate_random_times(lam, mu, number_of_samples, seed=42):
    """Generate interarrival and service times in minutes."""
    if lam <= 0 or mu <= 0:
        raise ValueError("Both lambda and mu must be positive.")
    if number_of_samples <= 0:
        raise ValueError("The number of samples must be positive.")

    rng = np.random.default_rng(seed)

    # Interarrival time follows Exponential(lambda)
    interarrival_times = rng.exponential(
        scale=1 / lam, size=number_of_samples
    )

    # Service time follows Exponential(mu)
    service_times = rng.exponential(
        scale=1 / mu, size=number_of_samples
    )

    return interarrival_times, service_times


def main():
    interarrival, service = generate_random_times(
        LAMBDA, MU, NUMBER_OF_SAMPLES, RANDOM_SEED
    )

    # Display a sample of generated values
    print("First 10 Interarrival Times (minutes):")
    print(np.round(interarrival[:10], 4))

    print("\nFirst 10 Service Times (minutes):")
    print(np.round(service[:10], 4))

    # Display theoretical and sample means
    print("\nTheoretical mean Interarrival Time =", 1 / LAMBDA)
    print("Sample mean Interarrival Time =", round(interarrival.mean(), 4))
    print("Theoretical mean Service Time =", 1 / MU)
    print("Sample mean Service Time =", round(service.mean(), 4))

    # Draw a separate histogram for each distribution
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    axes[0].hist(interarrival, bins=40, density=True, edgecolor="black")
    axes[0].set_title("Interarrival Times ~ Exponential(lambda)")
    axes[0].set_xlabel("Time (minutes)")
    axes[0].set_ylabel("Density")

    axes[1].hist(service, bins=40, density=True, edgecolor="black")
    axes[1].set_title("Service Times ~ Exponential(mu)")
    axes[1].set_xlabel("Time (minutes)")
    axes[1].set_ylabel("Density")

    fig.tight_layout()
    plt.savefig("Task2_2_Histograms.png", dpi=180)
    plt.show()


if __name__ == "__main__":
    main()

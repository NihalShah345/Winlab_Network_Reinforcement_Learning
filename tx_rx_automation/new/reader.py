import numpy as np
f = np.fromfile(open("fft1.txt"), dtype=np.float32)
shape1=f.shape
#print(shape1)
def compute_means(matrix, start=((shape1[0]//2) // 128) * 128, num_segments=5000):
    means = np.zeros(128)
    for i in range(num_segments):
        segment = matrix[start + i*128 : start + (i+1)*128]
        if segment.size == 128:
            means += segment
    means /= num_segments
    return means

print(compute_means(f))
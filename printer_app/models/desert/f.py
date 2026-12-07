import numpy as np
from scipy import ndimage
V=np.load('V.npy');T=np.load('Tr.npy');I=np.load('inkF.npy')
c=V[T].mean(1); ij=np.floor(c[:,:2]+[120,110]).astype(int)
inner=c[:,2]>9.5   # над рамкой
for k,mn in ((2,250),(0,12)):
    cnt=np.zeros((240,220,4)); np.add.at(cnt,(ij[inner,0],ij[inner,1],I[inner]),1)
    mask=cnt.argmax(2)==k; mask=ndimage.binary_closing(mask,iterations=2)
    lab,n=ndimage.label(mask); sz=ndimage.sum(mask,lab,range(n+1))
    small=(sz<mn)[lab]
    sel=inner&(I==k)&(small[ij[:,0],ij[:,1]]|~mask[ij[:,0],ij[:,1]])
    I[sel]=3; print(k,n,(sz>=mn).sum()-1,sel.sum())
np.save('inkF.npy',I); print(np.bincount(I,minlength=4))

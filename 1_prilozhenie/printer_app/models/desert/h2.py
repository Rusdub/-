import numpy as np
V=np.load('V.npy');T=np.load('Tr.npy');I=np.load('inkF.npy'); c=V[T].mean(1)
rock=(c[:,0]>-5)&(c[:,1]<-40); camel=(c[:,0]>50)&(c[:,1]>20)
I[(rock|camel)&(I==2)]=0
# сколько слоёв с каждым цветом
for k in range(4):
    z=c[I==k,2]
    if len(z): print(k,len(z),np.percentile(z,[0,1,99,100]).round(1))
I[c[:,2]>40.5]=0
np.save('inkF.npy',I)

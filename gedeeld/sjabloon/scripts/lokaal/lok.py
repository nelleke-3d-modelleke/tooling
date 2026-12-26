"""Lokale assen (m): x oost, y noord, oorsprong en z = 0 volgens plek.json. H = laserhoogte met gebouwen en bomen, HT = maaiveld, beide in m NAP; trek N ervan af."""
import json,os,numpy as np
P=os.path.dirname(os.path.abspath(__file__)); K=json.load(open(P+'/plek.json')); a,h=K['raster']; O=tuple(K['O']); N=K['N']; D=np.load(P+'/dsm.npy').astype(float); T=np.load(P+'/dtm.npy').astype(float)
def lok(X,Y): return np.asarray(X,float)-O[0],np.asarray(Y,float)-O[1]
def _v(A,x,y): i=np.clip(((h-O[1]-np.asarray(y))*2).astype(int),0,A.shape[0]-1); j=np.clip(((np.asarray(x)+O[0]-a)*2).astype(int),0,A.shape[1]-1); return A[i,j]
def H(x,y): return _v(D,x,y)
def HT(x,y): return _v(T,x,y)
def vol(A):
    """gaten in de laserhoogte (onder gebouwen, water) vullen met de dichtstbijzijnde waarde"""
    from scipy import ndimage
    n=np.isnan(A); return A[tuple(ndimage.distance_transform_edt(n,return_distances=False,return_indices=True))] if n.any() else A

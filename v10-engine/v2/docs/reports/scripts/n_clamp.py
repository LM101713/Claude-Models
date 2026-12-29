"""Clamp left after one hot day (23 -> 68 C), new screws: 2 cap screws, 6 shaft screws, crankpin screws without / with washer; torque -> pressure on the printed seat."""
import math
dT=45.; aA,aS=95e-6,14e-6; E=2000.
for lab,F0,A,L,s in(('01C, M3 x 8, 7 mm washer on the 6 mm bar',400,20.5,6.5,20000.),('shaft flange, M3 x 8, 53 mm2 round each screw',300,53.,3.,20000.)):
    k=1/(L/(E*A)+1/s+7/(200000*5.)); d=k*L*(aA-aS)*dT; r=[max(0,min(F0+d,p*A)-d) for p in(6,12)]; print(f'{lab}: {F0} N, +{d:.0f} N while hot, left cold {r[0]:.0f} to {r[1]:.0f} N')
print('flange: belt 20.4 N -> %.0f N mm; 3 screws on r 10, edge r 14: needs about %.0f N each'%(16.9*20.4,16.9*20.4/(3*10)))
for T in(.1,.2,.3,.5,.7,1.0): print(f'crankpin screw {T} N m: {T/(.3*.003):.0f} to {T/(.2*.003):.0f} N = {T/(.3*.003)/15:.0f} to {T/(.2*.003)/15:.0f} MPa on the 15.0 mm2 seat, {T/(.3*.003)/13:.0f} to {T/(.2*.003)/13:.0f} on the 13 mm2 land (limit 45)')
G=79000.; b,h=1.25,1.0; J=.171*b*h**3*1.25; J=.214; D=4.35
kw=4*G*J/(math.pi*D**3); tau=lambda F:F*D/2/(.22*b*h*h); print('DIN 7980 M3 by the coil formula: %.0f N/mm; steel shear limit 900 to 1000 MPa reached at %.0f to %.0f N, fully plastic about 1.5 x'%(kw,900*.22*1.25/(D/2),1000*.22*1.25/(D/2)))

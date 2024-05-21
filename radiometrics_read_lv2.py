'''
Created on 13 Aug 2018

@author: reno
'''
import os, re, sys, glob
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, tzinfo
import imp
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

module = imp.load_source('radiometrics', '/Users/reno/Google Drive/_Programming/Python/Development/radiometrics/radiometrics_read.py')
bsmwr  = module.radiometrics()

sdate = "20180712"
edate = "20180715"
sdatetime = datetime.strptime(sdate, "%Y%m%d")
edatetime = datetime.strptime(edate, "%Y%m%d")
delta_t = edatetime - sdatetime
#print(delta_t.days)
#itimedate = datetime.strptime(sdate, "%Y%m%d") + timedelta(days=1)
#print(itimedate)

#
# Input files are stored in daily directory
#
# --2018
#   --07
#     --01
#     --02
#        :
#     --31
#
# Under normal condition, each day directory contains each 
# level files. Instrument disruption may yield multiple level 
# files.The code below identify list of multiple level 1 files 
# where necessary. Otherwise returns only one file.
#
dain = "/Users/reno/Google Drive/[NIMS18]IOP/mwr.01"
#fn = "2018-04-10_00-04-09_lv1.csv"
nday = sdatetime
data = []
print("Number of days for iteration =", delta_t.days)
for j in range(delta_t.days+1):
    yy = nday.strftime("%Y")
    mm = nday.strftime("%m")
    dd = nday.strftime("%d")

    fdir = os.path.join(dain,yy,mm,dd)
    fn = []
    for file in os.listdir(fdir):
        if file.endswith("lv2.csv"):
            fn.append(os.path.join(fdir, file))
            nfn = len(fn)
            fn = sorted(fn)

    #out = bsmwr.prepare_original(f)
    for i in range(nfn):
        df = bsmwr.read_lv2_data(fn[i], "400")
        print('Filename =', fn[i])
        if not df.empty:
            data.append(df)
        else: print("Data is empty...")

    nday = nday + timedelta(days=1)

df = pd.concat(data)
df_new = df[df["400"] == 401]
z = df_new.loc[:,'0.00':'10.00'].values - 273.15
Z = z.T

#x = np.arange(0, hour_delta, 3)
# Make sure time difference should comply timezone, "utc=True"
elapsetime = df_new["DateTime"] - pd.to_datetime(sdate+'000000', format="%Y%m%d%H%M%S", utc=True)
#elapsetime = pd.to_datetime(sdate+'000000', format="%Y%m%d%H%M%S", utc=True)
#
# Convert datatime into any time unit
#
# x = x.astype('timedelta64[s]')
#
# where a letter "s" in "timedelta64[s]" represents 
# seconds, while a letter "h" is for hours, etc.
#
x = elapsetime.astype('timedelta64[h]')
y = df_new.columns[4:-1].values
y = np.asfarray(y, float)
X, Y = np.meshgrid(x, y)

plt.figure()
#ls = np.linspace(-1.5, 1.5, 31, endpoint=True)
#v = 20
v = np.linspace(-40, 40, 21, endpoint=True)
print(v)
#plt.contour(X, Y, Z, v, linewidths=0.2, colors='k')
plt.contourf(X, Y, Z, v, cmap=plt.cm.gist_ncar)

#plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
#plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,6)))
#plt.gca().xaxis.set_major_locator(mdates.DayLocator())
plt.colorbar(ticks=v)
#plt.ylim([0,20])
labels = np.arange(0, (delta_t.days + 1) * 24 + 6, 12)
print("delta_t.days =", delta_t.days)
print('labels =', labels)
labels_str = labels.astype(np.str)
plt.xticks(labels, labels_str, rotation='horizontal')
plt.title('MWR BOSW, Jul 2018')
plt.grid()
plt.show()

'''
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,3)))
plt.plot(df_new["DateTime"], df_new["TirK"], label='TirK')
#plt.plot(df_new["DateTime"], df_new["Rh"], label='RH%')
#plt.plot(df_new["DateTime"], df_new["Presmb"], label='Pressure [mb]')
#plt.plot(df_new["DateTime"], df_new["Rain"], label='Rain')
plt.xlabel('Hour [utc]')
plt.ylabel('T [degC]')
plt.title("Title")
plt.grid(True)
plt.legend()
plt.show()
'''

'''
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,3)))
plt.plot(df_new["DateTime"], df_new["TkBBK"],    label='TkBBK')
plt.plot(df_new["DateTime"], df_new["Ch51.248"], label='Ch51.248')
plt.plot(df_new["DateTime"], df_new["Ch51.760"], label='Ch51.760')
plt.plot(df_new["DateTime"], df_new["Ch52.280"], label='Ch52.280')
plt.plot(df_new["DateTime"], df_new["Ch52.804"], label='Ch52.804')
plt.plot(df_new["DateTime"], df_new["Ch53.336"], label='Ch53.336')
plt.plot(df_new["DateTime"], df_new["Ch53.848"], label='Ch53.848')
plt.plot(df_new["DateTime"], df_new["Ch54.940"], label='Ch54.940')
plt.plot(df_new["DateTime"], df_new["Ch55.500"], label='Ch55.500')
plt.plot(df_new["DateTime"], df_new["Ch56.020"], label='Ch56.020')
plt.plot(df_new["DateTime"], df_new["Ch56.660"], label='Ch56.660')
plt.plot(df_new["DateTime"], df_new["Ch57.288"], label='Ch57.288')
plt.plot(df_new["DateTime"], df_new["Ch57.964"], label='Ch57.964')
plt.plot(df_new["DateTime"], df_new["Ch58.800"], label='Ch58.800')
plt.xlabel('Date-Time')
plt.ylabel('Tb')
plt.title("Title")
plt.grid(True)
plt.legend()
plt.show()
'''
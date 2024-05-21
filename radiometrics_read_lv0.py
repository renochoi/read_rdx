'''
Created on 14 Aug 2018

@author: reno
'''
'''
Created on 13 Aug 2018

@author: reno
'''
import os, re, sys, glob
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import imp
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

module = imp.load_source('radiometrics', '/Users/reno/Google Drive/_Programming/Python/Development/radiometrics/radiometrics_read.py')
bsmwr  = module.radiometrics()

sdate = "20180702"
edate = "20180718"
sdatetime = datetime.strptime(sdate, "%Y%m%d")
edatetime = datetime.strptime(edate, "%Y%m%d")
ddatetime = edatetime - sdatetime
#print(ddatetime.days)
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
daou = "/Users/reno/Google Drive/[NIMS18]IOP/mwr.01"

#fn = "2018-04-10_00-04-09_lv1.csv"
nday = sdatetime
data = []
print("Number of days for iteration =", ddatetime.days)
for j in range(ddatetime.days+1):
    yy = nday.strftime("%Y")
    mm = nday.strftime("%m")
    dd = nday.strftime("%d")

    fdir = os.path.join(dain,yy,mm,dd)
    fn = []
    for file in os.listdir(fdir):
        if file.endswith("lv0.csv"):
            fn.append(os.path.join(fdir, file))
            nfn = len(fn)
            fn = sorted(fn)

    #out = bsmwr.prepare_original(f)
    for i in range(nfn):
#        df = bsmwr.read_lv0_data(fn[i], "90")
        df = bsmwr.read_lv0_data(fn[i], "15")
        print('Filename =', fn[i])
        if not df.empty:
            data.append(df)
        else: print("Data is empty...")

    nday = nday + timedelta(days=1)

#print(df)
#df_new = df[df["15"] == 16]

k_name = ['Ch22.234', 'Ch22.500', 'Ch23.034', 'Ch23.834', 
          'Ch25.000', 'Ch26.234', 'Ch28.000', 'Ch30.000']
v_name = ['Ch51.248', 'Ch51.760', 'Ch52.280', 'Ch52.804', 
          'Ch53.336', 'Ch53.848', 'Ch54.940', 'Ch55.500', 
          'Ch56.020', 'Ch56.660', 'Ch57.288', 'Ch57.964', 
          'Ch58.800']

'''
df_new = pd.concat(data)
print(df_new)

c = list(df_new)
hdr = c[3:-1]
for i in range(len(hdr)):
    plt.figure()
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
    plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
    plt.plot(df_new["DateTime"], df_new[hdr[i]], label=hdr[i], linewidth=0.5)
    #plt.plot(df_new["DateTime"], df_new["Rh"], label='RH%')
    #plt.plot(df_new["DateTime"], df_new["Presmb"], label='Pressure [mb]')
    #plt.plot(df_new["DateTime"], df_new["Rain"], label='Rain')
    plt.xlabel('Day, Jul 2018')
    plt.ylabel('Unit')
    plt.title("MP3000-A lv0 id90 (" + hdr[i] + "), BSWO")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(daou, "iop18_MWRgb_" + hdr[i] + ".png"), bbox_inches="tight", transparent=True)
'''

df = pd.concat(data)
id = 16
#id = 17
df_new = df[df["15"] == id]
print(df_new)

plt.figure()
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
#plt.plot(df_new["DateTime"], df_new["TkBBK"],    label='TkBBK', linewidth=0.5)
for i in range(len(k_name)):
    plt.plot(df_new['DateTime'], df_new['Vsky' + k_name[i]], label=k_name[i], linewidth=0.5)
if id == 16:
    for j in range(len(v_name)):
        plt.plot(df_new["DateTime"], df_new['Vsky' + v_name[j]], label=v_name[j], linewidth=0.5)

plt.xlabel('Day, Jul 2018')
plt.ylabel('Voltage')
plt.title("MP3000-A lv0 id" + str(id) + " (Vsky), BSWO")
plt.grid(True)
plt.subplots_adjust(right=0.9)
plt.tight_layout(rect=[0,0,0.75,1])
plt.legend(loc='upper center', bbox_to_anchor=(1.2,1), borderaxespad=0)
#plt.legend()
plt.savefig(os.path.join(daou, "iop18_MWRgb_lv0_" + str(id) + "_Vsky.png"), bbox_inches="tight", transparent=True)
#plt.show()


plt.figure()
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
#plt.plot(df_new["DateTime"], df_new["TkBBK"],    label='TkBBK', linewidth=0.5)
for i in range(len(k_name)):
    plt.plot(df_new['DateTime'], df_new['Vskynd' + k_name[i]], label=k_name[i], linewidth=0.5)
if id == 16:
    for j in range(len(v_name)):
        plt.plot(df_new["DateTime"], df_new['Vskynd' + v_name[j]], label=v_name[j], linewidth=0.5)

plt.xlabel('Day, Jul 2018')
plt.ylabel('Voltage')
plt.title("MP3000-A lv0 id" + str(id) + " (Vskynd), BSWO")
plt.grid(True)
plt.subplots_adjust(right=0.9)
plt.tight_layout(rect=[0,0,0.75,1])
plt.legend(loc='upper center', bbox_to_anchor=(1.2,1), borderaxespad=0)
#plt.legend()
plt.savefig(os.path.join(daou, "iop18_MWRgb_lv0_" + str(id) + "_Vskynd.png"), bbox_inches="tight", transparent=True)

plt.figure()
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
#plt.plot(df_new["DateTime"], df_new["TkBBK"],    label='TkBBK', linewidth=0.5)
for i in range(len(k_name)):
    plt.plot(df_new['DateTime'], df_new['Vsky' + k_name[i]] - df_new['Vskynd' + k_name[i]], label=k_name[i], linewidth=0.5)
if id == 16:
    for j in range(len(v_name)):
        plt.plot(df_new["DateTime"], df_new['Vsky' + v_name[j]] - df_new['Vskynd' + v_name[j]], label=v_name[j], linewidth=0.5)

plt.xlabel('Day, Jul 2018')
plt.ylabel('Voltage')
plt.title("MP3000-A lv0 id" + str(id) + " (VskyDiff), BSWO")
plt.grid(True)
plt.subplots_adjust(right=0.9)
plt.tight_layout(rect=[0,0,0.75,1])
plt.legend(loc='upper center', bbox_to_anchor=(1.2,1), borderaxespad=0)
#plt.legend()
plt.savefig(os.path.join(daou, "iop18_MWRgb_lv0_" + str(id) + "_VskyDiff.png"), bbox_inches="tight", transparent=True)
#plt.show()

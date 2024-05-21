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

id = 50
#id = 40

print("Number of days for iteration =", ddatetime.days)
for j in range(ddatetime.days+1):
    yy = nday.strftime("%Y")
    mm = nday.strftime("%m")
    dd = nday.strftime("%d")

    fdir = os.path.join(dain,yy,mm,dd)
    fn = []
    for file in os.listdir(fdir):
        if file.endswith("lv1.csv"):
            fn.append(os.path.join(fdir, file))
            nfn = len(fn)
            fn = sorted(fn)

    #out = bsmwr.prepare_original(f)
    for i in range(nfn):
        df = bsmwr.read_lv1_data(fn[i], str(id))
        print('Filename =', fn[i])
        if not df.empty:
            data.append(df)
        else: print("Data is empty...")

    nday = nday + timedelta(days=1)

k_name = ['Ch22.234', 'Ch22.500', 'Ch23.034', 'Ch23.834', 
          'Ch25.000', 'Ch26.234', 'Ch28.000', 'Ch30.000']
v_name = ['Ch51.248', 'Ch51.760', 'Ch52.280', 'Ch52.804', 
          'Ch53.336', 'Ch53.848', 'Ch54.940', 'Ch55.500', 
          'Ch56.020', 'Ch56.660', 'Ch57.288', 'Ch57.964', 
          'Ch58.800']

df_new = pd.concat(data)

#ts = pd.DataFrame(df["Ch23.000"], index=df["Record"])
'''
e_name = ["TirK", "Rh", "Presmb", "Rain"]
e_unit = [   "K","%RH",     "mb", "Unit"]
for i in range(len(e_name)):
    plt.figure()
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
    plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
    plt.plot(df_new["DateTime"], df_new[e_name[i]], label=e_name[i])
    plt.xlabel('July, 2018 [days]')
    plt.ylabel(e_unit[i])
    plt.title("MP3000-A lv1 id" + str(id) + " (" + e_name[i] + "), BSWO")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(daou, "iop18_MWRgb_lv1_" + str(id) + "_"+ e_name[i] + ".png"), 
                bbox_inches="tight", transparent=True)
    #plt.show()
'''

plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d'))
plt.gca().xaxis.set_major_locator(mdates.HourLocator(byhour=range(0,24,24)))
plt.plot(df_new["DateTime"], df_new["TkBBK"],    label='TkBBK', linewidth=0.5)
for i in range(len(k_name)):
    plt.plot(df_new['DateTime'], df_new[k_name[i]], label=k_name[i], linewidth=1.0)
for j in range(len(v_name)):
    plt.plot(df_new["DateTime"], df_new[v_name[j]], label=v_name[j], linewidth=0.5)
plt.xlabel('July, 2018 [days]')
plt.ylabel('Tb')
plt.title("MP3000-A lv1 id" + str(id) + " (Vsky), BSWO")
plt.grid(True)
plt.subplots_adjust(right=0.9)
plt.tight_layout(rect=[0,0,0.75,1])
plt.legend(loc='upper center', bbox_to_anchor=(1.2,1), borderaxespad=0)
#plt.legend()
plt.savefig(os.path.join(daou, "iop18_MWRgb_lv1_" + str(id) + "_Tb.png"), bbox_inches="tight", transparent=True)
#plt.show()

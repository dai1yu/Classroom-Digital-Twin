# -*- coding: utf-8 -*-
"""
智能制造课堂数字孪生可视化大屏
参考用户提供的“智能工厂数字孪生平台.py”大屏布局与科技UI风格重构。
部署：GitHub 根目录放置 1.py 和 requirements.txt，Streamlit Cloud 启动文件设为 1.py。
仅依赖 streamlit；三维场景由浏览器端 Three.js CDN 渲染，不依赖 pygame / plotly / pandas。
"""
import streamlit as st
import streamlit.components.v1 as components
import json
import re
import time
import uuid
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


st.set_page_config(
    page_title="课堂教学数字孪生平台",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 登录账号密码从 Streamlit Cloud -> 应用设置 -> 秘密 读取。
# 请在 Secrets 中配置 [login] 下的教师、学生账号和密码，切勿将真实密码提交到 GitHub。
try:
    _login_secrets = st.secrets["login"]
    _teacher_username = str(_login_secrets["teacher_username"]).strip()
    _teacher_password = str(_login_secrets["teacher_password"])
    _student_username = str(_login_secrets["student_username"]).strip()
    _student_password = str(_login_secrets["student_password"])
    if not all((_teacher_username, _teacher_password, _student_username, _student_password)):
        raise ValueError("教师和学生的账号、密码均不能为空。")
    if _teacher_username == _student_username:
        raise ValueError("教师账号和学生账号不能相同。")
    LOGIN_ACCOUNTS = {
        _teacher_username: {"password": _teacher_password, "role": "教师"},
        _student_username: {"password": _student_password, "role": "学生"},
    }
except Exception as _login_config_error:
    st.error("尚未正确配置登录账号。请进入 Streamlit Cloud 的应用设置 → 秘密，按页面提示填写 [login] 配置后重新运行。")
    st.stop()

st.markdown("""
<style>
#MainMenu,footer,header,[data-testid="stToolbar"],[data-testid="stDecoration"]{visibility:hidden!important;height:0!important}
.stApp{background:#04131e!important}
.block-container{padding:0!important;max-width:100%!important}
iframe{border:0!important}

/* 自动对刀演示弹窗 */
.tool-demo-mask{position:fixed;inset:0;z-index:10050;display:none;align-items:center;justify-content:center;padding:24px;background:rgba(1,9,18,.82);backdrop-filter:blur(12px)}
.tool-demo-mask.show{display:flex}
.tool-demo-window{width:min(980px,96vw);max-height:92vh;overflow:auto;border:1px solid rgba(52,205,222,.34);border-radius:18px;background:linear-gradient(145deg,#0b2030 0%,#071521 70%,#0a1b29 100%);box-shadow:0 28px 100px rgba(0,0,0,.62),0 0 42px rgba(21,190,211,.12);color:#e8f8fb}
.tool-demo-header{display:flex;justify-content:space-between;align-items:flex-start;padding:23px 26px 17px;border-bottom:1px solid rgba(115,195,210,.14)}
.tool-demo-kicker{font-size:10px;letter-spacing:2px;color:#41cbd8;font-weight:800}
.tool-demo-header h2{margin:7px 0 3px;font-size:23px;letter-spacing:1px;color:#f1fcff}
.tool-demo-header p{margin:0;color:#86aab8;font-size:12px}
.tool-demo-close{border:1px solid rgba(150,207,218,.2);background:#102b3b;color:#a9d6df;border-radius:9px;width:34px;height:34px;cursor:pointer}
.tool-demo-statusbar{margin:16px 26px 0;padding:11px 14px;display:flex;align-items:center;gap:10px;border:1px solid rgba(67,197,214,.2);border-radius:9px;background:rgba(15,55,69,.46);font-size:12px}
.tool-demo-live{width:8px;height:8px;border-radius:50%;background:#4ce2b5;box-shadow:0 0 12px #4ce2b5}
.tool-demo-step{margin-left:auto;color:#7faab7;font-size:10px;letter-spacing:1px}
.tool-demo-main{display:grid;grid-template-columns:1.25fr .9fr;gap:17px;padding:18px 26px}
.tool-demo-visual,.tool-demo-side{border:1px solid rgba(110,184,199,.16);border-radius:12px;background:rgba(6,22,34,.62);padding:15px}
.tool-visual-label,.tool-demo-label{font-size:11px;color:#8bb5c1;letter-spacing:.6px;font-weight:700;margin-bottom:12px}
.tool-machine-scene{height:205px;position:relative;overflow:hidden;border-radius:9px;background:radial-gradient(ellipse at 50% 78%,rgba(28,116,139,.22),transparent 54%),linear-gradient(180deg,#0c2636,#071521);border:1px solid rgba(80,176,196,.13)}
.tool-machine-scene:after{content:"";position:absolute;left:0;right:0;bottom:31px;height:1px;background:rgba(89,184,203,.28)}
.tool-spindle{position:absolute;top:14px;left:50%;transform:translateX(-50%);width:66px;height:65px;background:linear-gradient(90deg,#526b78,#b7cbd0 45%,#435b68);border:1px solid #7898a2;border-radius:7px 7px 3px 3px;box-shadow:0 5px 18px #0008;z-index:2}
.tool-spindle-cap{height:12px;background:linear-gradient(90deg,#304955,#d0e0e2,#344c59);border-radius:6px 6px 0 0}
.tool-bit{position:absolute;left:29px;top:63px;width:8px;height:65px;background:linear-gradient(90deg,#718c96,#e0edef,#617d88);border-radius:0 0 2px 2px;transition:transform 1.5s ease}
.tool-tip{position:absolute;left:30px;top:125px;width:6px;height:8px;background:#e4f5f7;clip-path:polygon(0 0,100% 0,50% 100%)}
.tool-setter{position:absolute;left:calc(50% - 57px);bottom:17px;width:114px;height:48px;z-index:1;text-align:center}
.tool-setter-top{height:8px;background:linear-gradient(90deg,#d6e4e6,#7e9ca5,#e5f0f1);border-radius:3px;box-shadow:0 0 14px rgba(74,208,225,.3)}
.tool-setter-body{margin:0 auto;width:76px;height:31px;background:linear-gradient(90deg,#334f5c,#829da5,#263f4c);border:1px solid #72939e;border-top:0}
.tool-setter span{font-size:8px;letter-spacing:1px;color:#6f9aa8;display:block;margin-top:3px}
.tool-travel-line{position:absolute;top:143px;left:calc(50% + 25px);height:1px;width:70px;background:rgba(73,197,213,.45)}
.tool-travel-line i{display:block;width:7px;height:7px;border-radius:50%;background:#4ce2b5;box-shadow:0 0 9px currentColor;transform:translate(0,-3px);transition:all 1s}
.tool-contact-glow{position:absolute;left:50%;bottom:58px;width:90px;height:24px;transform:translateX(-50%);border-radius:50%;background:transparent;transition:all .4s}
.tool-contact-glow.triggered{background:rgba(255,76,93,.24);box-shadow:0 0 25px rgba(255,76,93,.55)}
.tool-distance-row{display:flex;justify-content:space-between;margin:13px 1px 7px;color:#8baeb9;font-size:11px}
.tool-distance-row b{font-size:15px;color:#eafcff;font-variant-numeric:tabular-nums}
.tool-distance-track{height:6px;background:#173444;border-radius:8px;overflow:hidden}
.tool-distance-track i{display:block;width:100%;height:100%;background:linear-gradient(90deg,#43dfb0,#f2b84c,#ff586a);border-radius:8px;transition:width 1s}
.tool-demo-caption{font-size:11px;color:#a9c7cf;line-height:1.6;margin-top:12px;min-height:34px}
.tool-demo-lamps{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin-bottom:20px}
.demo-lamp{padding:10px 5px 8px;text-align:center;border:1px solid rgba(125,183,196,.15);border-radius:8px;background:rgba(12,38,52,.7);opacity:.45}
.demo-lamp i{display:block;width:15px;height:15px;margin:0 auto 6px;border-radius:50%;background:#42545b;border:2px solid #71818a}
.demo-lamp span{display:block;font-size:11px;color:#d9eef1;font-weight:700}
.demo-lamp small{display:block;font-size:9px;color:#7e9eaa;margin-top:3px}
.demo-lamp.active{opacity:1;border-color:rgba(86,203,217,.45);background:rgba(18,65,77,.6)}
.demo-lamp.green.active i{background:#43e1ad;box-shadow:0 0 16px #43e1ad;border-color:#b5ffe4}
.demo-lamp.amber.active i{background:#ffbd4e;box-shadow:0 0 16px #ffbd4e;border-color:#ffe4a9}
.demo-lamp.red.active i{background:#ff5367;box-shadow:0 0 16px #ff5367;border-color:#ffc0c7}
.demo-coordinate-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:7px}
.demo-coordinate-grid>div{padding:10px 7px;border-radius:7px;background:#0b2a3a;border:1px solid rgba(103,180,195,.12)}
.demo-coordinate-grid small{display:block;color:#7fa6b2;font-size:9px;margin-bottom:7px}
.demo-coordinate-grid b{font-size:13px;color:#e8fbff;font-variant-numeric:tabular-nums}
.demo-coordinate-grid em{font-style:normal;font-size:9px;color:#7b9ca8;margin-left:2px}
.demo-offset-card{margin-top:9px;padding:12px;border-radius:8px;border:1px solid rgba(63,209,174,.22);background:rgba(20,81,72,.18)}
.demo-offset-card small,.demo-offset-card span{display:block;color:#81aaa9;font-size:9px}
.demo-offset-card strong{display:block;margin:5px 0;color:#65e6bc;font-size:17px}
.tool-demo-timeline{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0 26px 17px}
.demo-stage{display:flex;align-items:center;gap:8px;color:#6f929f;font-size:10px;padding:8px;border-bottom:2px solid #183746}
.demo-stage i{font-style:normal;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;background:#173747;color:#8bb5c0;font-size:9px}
.demo-stage.active{color:#dffaff;border-color:#35cbd9}.demo-stage.active i{background:#1c7180;color:#fff;box-shadow:0 0 12px #20b6c9}
.tool-demo-footer{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 26px;border-top:1px solid rgba(115,195,210,.14)}
.tool-demo-footnote{font-size:10px;color:#7195a2}
.tool-demo-restart{border:1px solid #28bfd0;background:linear-gradient(135deg,#11788b,#0d5368);color:#eaffff;padding:10px 18px;border-radius:8px;font-weight:700;cursor:pointer}
.tool-demo-restart:disabled{opacity:.55;cursor:wait}
.tool-demo-report{margin:0 26px 20px;padding:12px 15px;border:1px solid rgba(69,224,177,.3);border-radius:9px;background:rgba(25,109,80,.18)}
.tool-demo-report[hidden]{display:none}.tool-demo-report b{display:block;color:#62e8b7;font-size:13px}.tool-demo-report span{display:block;color:#9bc8bc;font-size:10px;margin-top:5px}
.tool-demo-data-panel{margin-top:18px;padding:14px 13px 13px;border:1px solid rgba(91,190,204,.25);border-radius:10px;background:linear-gradient(145deg,rgba(13,48,63,.76),rgba(5,25,38,.88));box-shadow:inset 0 0 18px rgba(13,130,150,.06)}
.tool-demo-data-panel .tool-demo-label{margin-bottom:12px;color:#91c5ce}
.tool-demo-data-panel .demo-coordinate-grid>div{min-height:68px;padding:11px 9px;background:rgba(12,48,65,.78);border-color:rgba(111,190,205,.22)}
.tool-demo-data-panel .demo-coordinate-grid b{font-size:15px}
.tool-demo-data-panel .demo-offset-card{margin-top:11px;padding:13px 14px}
.tool-return-panel{margin-top:12px;padding:12px 14px 13px;border:1px solid rgba(70,174,190,.28);border-radius:9px;background:linear-gradient(135deg,rgba(8,37,51,.94),rgba(5,23,35,.96));box-shadow:inset 0 0 16px rgba(17,125,145,.07)}
.tool-return-head{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:8px;color:#91b9c4;font-size:11px}
.tool-return-head b{font-size:16px;color:#e8fbff;font-weight:800;white-space:nowrap;font-variant-numeric:tabular-nums}
.tool-return-track{height:6px;border-radius:8px;background:#173746;overflow:hidden}
.tool-return-track i{display:block;width:100%;height:100%;border-radius:8px;background:linear-gradient(90deg,#37dcb2,#e9bd55,#ff6570);transition:width .25s}
.tool-return-message{margin-top:9px;color:#a9c7cf;font-size:11px;line-height:1.6}
@media(max-width:680px){.tool-return-head b{font-size:13px}.tool-demo-data-panel{margin-top:12px}}
@media(max-width:680px){.tool-demo-mask{padding:8px}.tool-demo-main{grid-template-columns:1fr;padding:12px}.tool-demo-header{padding:16px}.tool-demo-statusbar{margin:12px 16px 0}.tool-demo-timeline{padding:0 12px 12px}.tool-demo-footer{padding:12px 16px}.tool-demo-window{max-height:96vh}.tool-demo-header h2{font-size:19px}}

</style>
""", unsafe_allow_html=True)

html = r"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>课堂数字孪生平台</title>
<style>
*{box-sizing:border-box}
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#04131e;color:#d9faff;font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif}
:root{--cyan:#16d9df;--blue:#168ba8;--line:rgba(26,220,230,.48);--panel:rgba(3,24,34,.86)}
#app{position:relative;width:100vw;height:100vh;min-height:680px;overflow:hidden;background:radial-gradient(ellipse at 50% 48%,rgba(0,111,132,.20),transparent 56%),linear-gradient(180deg,#061724 0%,#06121b 100%)}
#scene{position:absolute;inset:0;width:100%;height:100%;z-index:0;display:block}
.topbar{position:absolute;z-index:5;left:0;right:0;top:0;height:68px;background:linear-gradient(180deg,rgba(3,19,29,.98),rgba(3,19,29,.62));border-bottom:1px solid rgba(31,214,224,.35);display:flex;align-items:center;justify-content:space-between;padding:0 22px}
.brand{font-size:23px;font-weight:800;letter-spacing:4px;color:#dffcff;text-shadow:0 0 15px #00d9e9}
.brand small{display:block;font-size:9px;letter-spacing:2.5px;color:#56b8c4;margin-top:4px;font-weight:400}
.top-actions{display:flex;align-items:center;gap:8px}
.top-btn{border:1px solid rgba(31,219,226,.55);background:rgba(0,128,145,.18);color:#9ffaff;padding:8px 13px;cursor:pointer;font-size:11px;letter-spacing:1px;clip-path:polygon(8px 0,100% 0,100% calc(100% - 8px),calc(100% - 8px) 100%,0 100%,0 8px)}
.top-btn.active,.top-btn:hover{background:rgba(0,205,210,.35);box-shadow:0 0 14px rgba(0,224,230,.28)}
.clock{font-size:11px;color:#83cbd2;margin-left:10px;min-width:135px;text-align:right}
.corner{position:absolute;z-index:2;top:78px;left:50%;transform:translateX(-50%);font-size:9px;letter-spacing:2px;color:#3295a7;text-shadow:0 0 8px #087b8e;white-space:nowrap}
.panel{position:absolute;z-index:3;width:248px;background:linear-gradient(135deg,rgba(3,26,37,.93),rgba(3,18,29,.82));border:1px solid var(--line);box-shadow:0 0 20px rgba(0,207,222,.10),inset 0 0 22px rgba(0,150,170,.08);padding:12px 13px 11px;backdrop-filter:blur(8px)}
.panel:before,.panel:after{content:"";position:absolute;width:34px;height:2px;background:var(--cyan);box-shadow:0 0 8px var(--cyan)}
.panel:before{left:-1px;top:-1px}.panel:after{right:-1px;bottom:-1px}
.left{left:15px;top:88px;bottom:108px;overflow:auto;scrollbar-width:thin;scrollbar-color:#176477 transparent}
.right{right:15px;top:88px;bottom:108px;overflow:auto;scrollbar-width:thin;scrollbar-color:#176477 transparent}
.panel-title{font-size:14px;letter-spacing:1px;color:#b8faff;border-bottom:1px solid rgba(38,211,221,.32);padding:0 0 9px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.panel-title span{font-size:9px;color:#5bcbd3;letter-spacing:1px;font-weight:400}
.section-label{font-size:10px;color:#57c8d1;margin:11px 0 7px;display:flex;align-items:center;gap:7px}
.section-label:before{content:"";width:5px;height:5px;background:#19dce2;box-shadow:0 0 8px #19dce2}
.device{display:flex;justify-content:space-between;align-items:center;padding:7px 7px;margin:5px 0;border:1px solid rgba(27,170,185,.18);background:rgba(12,73,86,.18);font-size:10px;color:#b8dfe3;cursor:pointer}
.device:hover,.device.selected{border-color:#14dce3;background:rgba(0,175,190,.22);color:#e1ffff}
.dot{width:7px;height:7px;border-radius:50%;display:inline-block;margin-right:7px;background:#23e7a5;box-shadow:0 0 8px #23e7a5}
.dot.warn{background:#ffba45;box-shadow:0 0 8px #ffba45}.dot.off{background:#768a91;box-shadow:none}
.status{color:#39e9bd;font-size:9px}.status.warn{color:#ffc15b}.status.off{color:#a1afb4}
.metric-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}
.metric{padding:8px 8px;background:rgba(10,72,86,.28);border:1px solid rgba(27,184,195,.23);min-height:61px}
.metric label{display:block;color:#6dbbc4;font-size:9px;margin-bottom:6px}
.metric strong{font-size:18px;color:#d7ffff;font-weight:600}.metric em{font-size:9px;color:#4de0d9;font-style:normal;margin-left:3px}
.bar-row{margin:9px 0;font-size:9px;color:#8ecbd0;display:grid;grid-template-columns:55px 1fr 30px;gap:6px;align-items:center}
.bar{height:5px;background:rgba(125,190,197,.18);overflow:hidden}.bar i{display:block;height:100%;background:linear-gradient(90deg,#087c9b,#22e6d9);box-shadow:0 0 8px #14cfd9}
.ring-wrap{display:flex;align-items:center;gap:11px;padding:5px 1px}
.ring{width:72px;height:72px;flex:none;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#14d9db 0 94%,#16667a 94% 100%);position:relative}
.ring:after{content:"";position:absolute;inset:7px;background:#09202a;border-radius:50%}.ring b{z-index:1;font-size:17px;color:#e1ffff;font-weight:600}
.ring-info{font-size:9px;color:#7fc4cb;line-height:1.9}.ring-info strong{font-size:13px;color:#d9ffff}
.chart{height:112px;width:100%;display:block}
.chart-labels{display:flex;justify-content:space-between;color:#5d9eaa;font-size:8px;margin-top:-2px}
.alert{border-left:3px solid #ffba45;background:rgba(16,44,59,.75);padding:7px 7px;margin:6px 0;font-size:9px;color:#a9d5dc;line-height:1.5}
.alert.ok{border-left-color:#21dba9}.alert.red{border-left-color:#ff5964}
.camera{height:150px;border:1px solid rgba(31,214,224,.48);position:relative;overflow:hidden;background:linear-gradient(180deg,#1d3944 0%,#36545a 46%,#172d37 47%,#0b202b 100%);box-shadow:inset 0 0 24px rgba(0,0,0,.55)}
.camera:before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(39,130,146,.22) 1px,transparent 1px),linear-gradient(90deg,rgba(39,130,146,.22) 1px,transparent 1px);background-size:19px 19px}
.cam-machine{position:absolute;bottom:22px;width:24%;height:58px;background:linear-gradient(135deg,#b9c8c9 0%,#627c84 42%,#243e49 100%);border:1px solid #9acbd2;box-shadow:0 0 12px rgba(0,220,230,.15);clip-path:polygon(8% 0,92% 0,100% 100%,0 100%)}
.cam-machine:after{content:"";position:absolute;left:16%;right:16%;top:8px;height:27px;background:linear-gradient(145deg,#102d39,#06151e);border:2px solid #9bb8bd;box-shadow:inset 0 0 8px #08788c}
.cam-label{position:absolute;top:7px;left:8px;font-size:8px;color:#ff6975;text-shadow:0 0 5px #ff2438}.cam-time{position:absolute;bottom:5px;right:8px;font-size:8px;color:#a5dce2}
.bottom{position:absolute;z-index:4;left:15px;right:15px;bottom:10px;height:78px;display:grid;grid-template-columns:1.25fr 1fr 1fr 1fr 1.25fr;gap:8px}
.bottom-card{background:linear-gradient(135deg,rgba(3,28,41,.94),rgba(4,22,34,.86));border:1px solid rgba(28,179,195,.38);padding:10px 12px;position:relative;box-shadow:0 0 12px rgba(0,180,200,.06)}
.bottom-card label{display:block;color:#6dbbc4;font-size:9px;margin-bottom:7px}.bottom-card strong{font-size:20px;color:#d9ffff;font-weight:600}.bottom-card small{font-size:9px;color:#45c9d6;margin-left:4px}
.bottom-card:first-child strong{font-size:19px}.bottom-card:last-child strong{color:#39e8b6}
.bottom-card .spark{position:absolute;right:14px;top:27px;color:#18d9df;font-size:20px}
.actionbar{position:absolute;z-index:6;left:50%;transform:translateX(-50%);bottom:105px;display:flex;gap:7px}
.action{border:1px solid rgba(31,219,226,.62);background:rgba(3,38,54,.92);color:#bffaff;padding:8px 14px;font-size:10px;letter-spacing:1px;cursor:pointer}
.action:hover,.action.active{background:rgba(0,173,190,.35);box-shadow:0 0 12px rgba(0,220,230,.25)}
.toast{position:absolute;z-index:10;left:50%;top:82px;transform:translateX(-50%);padding:9px 18px;background:rgba(4,42,55,.96);border:1px solid #1bbdca;color:#cfffff;font-size:11px;opacity:0;pointer-events:none;transition:opacity .2s}
.toast.show{opacity:1}
.legend{position:absolute;z-index:2;left:50%;top:112px;transform:translateX(-50%);font-size:9px;color:#77b9c4;letter-spacing:1px;white-space:nowrap}

.video-demo-entry{margin-top:13px;padding:9px 10px;border:1px solid rgba(31,219,226,.48);background:linear-gradient(100deg,rgba(0,128,145,.24),rgba(5,38,52,.65));display:flex;align-items:center;justify-content:space-between;gap:8px;cursor:pointer;color:#c9fbff;font-size:10px;transition:.2s}
.video-demo-entry:hover{border-color:#20e8ed;background:rgba(0,170,190,.30);box-shadow:0 0 13px rgba(0,220,230,.18)}
.video-demo-entry .demo-left{display:flex;align-items:center;gap:8px}
.video-demo-entry .demo-play{width:27px;height:27px;border:1px solid rgba(36,224,232,.65);border-radius:50%;display:grid;place-items:center;color:#27e5e8;font-size:12px}
.video-demo-entry small{display:block;color:#69b9c4;font-size:8px;margin-top:3px}

.theory-entry{margin-top:8px;border-color:rgba(86,180,255,.42);background:linear-gradient(100deg,rgba(30,105,160,.22),rgba(5,38,52,.65))}
.theory-entry:hover{border-color:#69bfff;background:rgba(30,120,180,.28);box-shadow:0 0 13px rgba(70,170,255,.16)}
.theory-play{border-color:rgba(100,185,255,.7)!important;color:#7fc8ff!important}
.theory-modal-mask{display:none;position:absolute;z-index:42;inset:0;background:rgba(0,7,13,.88);align-items:center;justify-content:center;padding:20px}
.theory-modal-mask.show{display:flex}
.theory-modal{width:min(940px,96vw);max-height:92vh;overflow:auto;background:linear-gradient(145deg,#092b3b,#061925);border:1px solid rgba(75,184,235,.62);box-shadow:0 0 36px rgba(30,145,210,.2);padding:18px}
.theory-head{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:12px;border-bottom:1px solid rgba(75,184,235,.25)}
.theory-title{font-size:16px;color:#d9f5ff;letter-spacing:1px}.theory-sub{font-size:10px;color:#75adbf;margin-top:5px}
.theory-close{width:32px;height:32px;border:1px solid rgba(75,184,235,.4);background:rgba(0,90,130,.2);color:#c7efff;font-size:18px;cursor:pointer}
.theory-meta{display:flex;flex-wrap:wrap;gap:9px;margin:13px 0;color:#83b8c8;font-size:10px}
.theory-meta span{padding:6px 9px;border:1px solid rgba(75,184,235,.2);background:rgba(5,39,57,.65);border-radius:4px}
.theory-progress{height:5px;background:rgba(90,150,170,.16);margin:10px 0 16px;border-radius:5px;overflow:hidden}
.theory-progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,#28b8d6,#79d5ff);transition:width .2s}
.theory-question{padding:14px;margin:0 0 11px;border:1px solid rgba(75,184,235,.2);background:rgba(5,35,52,.62);border-radius:5px}
.theory-question h3{font-size:12px;color:#d4f1f8;line-height:1.8;margin:0 0 10px}
.theory-qno{color:#62c8ec;margin-right:7px}
.theory-option{display:flex;gap:8px;align-items:flex-start;padding:8px 10px;margin-top:6px;border:1px solid rgba(90,160,180,.15);background:rgba(4,24,37,.45);color:#a9d3df;font-size:11px;cursor:pointer;border-radius:4px}
.theory-option:hover{border-color:rgba(70,190,230,.5);background:rgba(20,95,125,.2)}
.theory-option input{accent-color:#31c6e2;margin-top:2px}
.theory-option.correct{border-color:rgba(55,220,160,.55);color:#78edc4;background:rgba(20,130,90,.12)}
.theory-option.wrong{border-color:rgba(255,105,120,.55);color:#ff9ba6;background:rgba(150,40,55,.12)}
.theory-actions{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:14px}
.theory-actions button{padding:9px 16px;border:1px solid rgba(75,184,235,.45);background:rgba(0,100,145,.24);color:#c8f1ff;cursor:pointer;border-radius:4px;font-size:11px}
.theory-actions button.primary{background:linear-gradient(120deg,#117e9a,#0c526f);border-color:#3bc7e7}
.theory-actions button:disabled{opacity:.4;cursor:not-allowed}
.theory-result{display:none;margin-top:15px;padding:17px;border:1px solid rgba(70,200,180,.35);background:rgba(6,54,61,.45);color:#bdebf0;line-height:1.9}
.theory-result.show{display:block}.theory-result strong{font-size:25px;color:#73e8cb}
.theory-explain{font-size:10px;color:#8ebbc7;margin-top:5px}
@media(max-width:760px){.theory-modal-mask{padding:7px}.theory-modal{padding:11px}.theory-actions{flex-wrap:wrap}}

.video-modal-mask{display:none;position:absolute;z-index:30;inset:0;background:rgba(0,7,13,.84);align-items:center;justify-content:center;padding:24px}
.video-modal-mask.show{display:flex}
.video-modal{width:min(900px,94vw);max-height:90vh;overflow:auto;background:linear-gradient(145deg,#092b3b,#061925);border:1px solid rgba(31,219,226,.72);box-shadow:0 0 34px rgba(0,190,210,.24);padding:16px}
.video-modal-head{display:flex;align-items:center;justify-content:space-between;gap:12px;border-bottom:1px solid rgba(31,219,226,.28);padding-bottom:11px;margin-bottom:12px}
.video-modal-title{font-size:14px;color:#d7ffff;letter-spacing:1px}
.video-modal-sub{font-size:9px;color:#68b9c5;margin-top:4px}
.video-close{border:1px solid rgba(31,219,226,.45);background:rgba(0,90,110,.22);color:#bffaff;font-size:18px;width:32px;height:32px;cursor:pointer}
.video-stage{background:#020a10;border:1px solid rgba(31,219,226,.25);min-height:220px;display:grid;place-items:center}
.video-stage video{display:block;width:100%;max-height:66vh;background:#000}
.video-empty{padding:42px 18px;text-align:center;color:#8bcbd2;font-size:12px;line-height:2}
.video-empty b{display:block;color:#d7ffff;font-size:14px;margin-bottom:8px}
.video-hint{font-size:10px;color:#72b9c2;line-height:1.8;margin-top:10px}
.video-hint code{color:#b9ffff;background:rgba(0,0,0,.25);padding:2px 5px}
@media(max-width:760px){.video-modal-mask{padding:8px}.video-modal{padding:10px}.video-stage{min-height:180px}}

.modal-mask{display:none;position:absolute;z-index:20;inset:0;background:rgba(0,8,14,.72);align-items:center;justify-content:center}
.modal-mask.show{display:flex}.modal{width:min(520px,90vw);background:#082638;border:1px solid #20c9d6;box-shadow:0 0 30px #08798b;padding:18px}
.modal-head{display:flex;justify-content:space-between;border-bottom:1px solid #1b6677;padding-bottom:10px;color:#cfffff}
.modal-body{font-size:12px;line-height:2;color:#a9d5dc}.close-btn{background:none;border:0;color:#8fefff;font-size:18px;cursor:pointer}
@media(max-width:1050px){.panel{width:220px}.left{left:8px}.right{right:8px}.top-actions{gap:4px}.top-btn{padding:7px 8px;font-size:9px}.brand{font-size:18px}.bottom{left:8px;right:8px;gap:5px}.bottom-card{padding:8px}.bottom-card strong{font-size:16px}}
@media(max-width:760px){.topbar{height:58px;padding:0 10px}.brand{font-size:14px;letter-spacing:1px}.brand small{font-size:7px}.top-actions .top-btn{display:none}.clock{font-size:9px;min-width:110px}.panel{width:185px;padding:9px}.left{top:76px;bottom:100px}.right{top:76px;bottom:100px}.panel-title{font-size:11px}.device{font-size:8px;padding:5px}.metric strong{font-size:14px}.bottom{height:70px;bottom:8px}.bottom-card label{font-size:7px}.bottom-card strong{font-size:12px}.bottom-card small{font-size:7px}.actionbar{bottom:83px}.action{padding:6px 8px;font-size:8px}.corner,.legend{display:none}}

/* ===== 面板精细化升级：层次、信息密度与可读性 ===== */
.panel{
  width:286px;padding:15px 15px 14px;
  background:
    linear-gradient(145deg,rgba(7,34,48,.96),rgba(3,17,29,.94) 62%,rgba(4,27,39,.96));
  border:1px solid rgba(49,210,221,.38);
  border-radius:3px;
  box-shadow:0 14px 38px rgba(0,0,0,.34),0 0 24px rgba(0,198,214,.09),inset 0 1px 0 rgba(180,250,255,.06);
  backdrop-filter:blur(14px);
}
.panel:before,.panel:after{width:48px;height:2px;background:linear-gradient(90deg,#1ce4e7,#1686a4);box-shadow:0 0 12px rgba(22,217,223,.7)}
.left,.right{top:86px;bottom:108px;scrollbar-width:thin;scrollbar-color:rgba(29,176,192,.55) transparent}
.panel-title{
  position:relative;font-size:14px;font-weight:700;letter-spacing:1.5px;
  padding:1px 0 12px 11px;margin-bottom:12px;
  border-bottom:1px solid rgba(49,190,203,.25);
  color:#e0fbff;text-shadow:0 0 12px rgba(34,209,222,.18)
}
.panel-title:before{content:"";position:absolute;left:0;top:2px;bottom:13px;width:3px;background:linear-gradient(180deg,#39f3ec,#167eaa);box-shadow:0 0 10px #13cbd8}
.panel-title span{font-size:8px;color:#6faeb9;letter-spacing:1.2px}
.section-label{
  margin:15px 0 8px;font-size:10px;font-weight:700;letter-spacing:1px;color:#8bdde3;
}
.section-label:before{width:4px;height:12px;border-radius:2px;box-shadow:0 0 9px #19dce2}
.device{
  position:relative;min-height:46px;padding:8px 9px;margin:5px 0;
  border:1px solid rgba(72,154,169,.18);border-radius:3px;
  background:linear-gradient(100deg,rgba(13,57,71,.50),rgba(7,34,48,.48));
  transition:background .18s,border-color .18s,transform .18s,box-shadow .18s;
}
.device:hover{transform:translateX(2px);border-color:rgba(42,219,226,.55);box-shadow:0 0 14px rgba(0,196,211,.10)}
.device.selected{
  border-color:rgba(44,235,229,.75);
  background:linear-gradient(100deg,rgba(0,144,158,.30),rgba(10,49,65,.72));
  box-shadow:inset 3px 0 0 #1de1df,0 0 16px rgba(0,196,211,.12);
}
.device>span{display:flex;align-items:center;min-width:0;font-size:10px}
.device .dot{width:7px;height:7px;flex:none;margin-right:9px}
.device b.status{font-size:9px;white-space:nowrap;padding:3px 6px;border-radius:2px;background:rgba(24,201,147,.10)}
.device b.status.warn{background:rgba(255,186,69,.12)}

.device b.status.ready{color:#70e8c4;background:rgba(24,201,147,.12);border:1px solid rgba(48,220,168,.20)}
.device .dot.ready{background:#25dfad;box-shadow:0 0 9px rgba(37,223,173,.85)}
.equipment-toggle{cursor:pointer;user-select:none;min-height:26px;transition:color .18s}
.equipment-toggle:hover{color:#c9ffff}
.equipment-toggle-title{font-weight:700}
.equipment-toggle .section-note{pointer-events:none}
.toggle-caret{display:inline-flex;align-items:center;justify-content:center;width:19px;height:19px;margin-left:8px;border:1px solid rgba(56,198,207,.30);border-radius:3px;color:#70e4e4;font-size:15px;transition:transform .22s,background .22s}
.equipment-toggle[aria-expanded="true"] .toggle-caret{transform:rotate(180deg);background:rgba(19,169,181,.15)}
.equipment-list{display:grid;gap:5px;overflow:hidden;animation:equipmentDrop .24s ease-out}
.equipment-list[hidden]{display:none}
@keyframes equipmentDrop{from{opacity:0;transform:translateY(-7px)}to{opacity:1;transform:translateY(0)}}
.diagnostic-box{padding:12px;border:1px solid rgba(48,174,188,.24);border-radius:3px;background:linear-gradient(145deg,rgba(8,48,63,.65),rgba(4,24,37,.76))}
.diagnostic-head{display:flex;align-items:center;gap:9px;margin-bottom:10px;color:#d9fbff;font-weight:700}
.diagnostic-pulse{width:9px;height:9px;border-radius:50%;background:#ffbf58;box-shadow:0 0 0 0 rgba(255,191,88,.5);animation:diagnosticPulse 1.1s infinite}
.diagnostic-pulse.done{background:#2de0ad;animation:none;box-shadow:0 0 9px rgba(45,224,173,.7)}
@keyframes diagnosticPulse{70%{box-shadow:0 0 0 8px rgba(255,191,88,0)}100%{box-shadow:0 0 0 0 rgba(255,191,88,0)}}
.diagnostic-steps{display:grid;gap:7px;margin:10px 0}
.diagnostic-step{display:flex;justify-content:space-between;gap:10px;padding:7px 8px;border:1px solid rgba(72,148,161,.15);background:rgba(5,32,45,.42);font-size:11px;color:#9fcbd0}
.diagnostic-step b{font-size:10px;color:#ffc66e;white-space:nowrap}
.diagnostic-step b.pass{color:#5be0b5}
.diagnostic-progress{height:5px;border-radius:6px;background:rgba(117,172,181,.15);overflow:hidden;margin-top:10px}
.diagnostic-progress i{display:block;width:18%;height:100%;border-radius:6px;background:linear-gradient(90deg,#e5a747,#2ce0b0);transition:width .45s}
.diagnostic-result{margin-top:10px;padding:9px;border-left:3px solid #2bdca9;background:rgba(27,164,125,.10);color:#a9f2d9;font-size:11px;line-height:1.8}

.dispatch-report{position:relative;overflow:hidden;padding:17px;border:1px solid rgba(48,190,199,.28);border-radius:4px;background:radial-gradient(ellipse at 85% 0%,rgba(14,169,179,.16),transparent 42%),linear-gradient(145deg,rgba(8,48,63,.82),rgba(4,23,36,.92))}
.dispatch-report:after{content:"";position:absolute;right:-35px;top:-45px;width:140px;height:140px;border:1px solid rgba(50,217,220,.13);border-radius:50%;box-shadow:0 0 0 14px rgba(50,217,220,.025),0 0 0 30px rgba(50,217,220,.018);pointer-events:none}
.dispatch-success{display:flex;align-items:center;gap:10px;margin-bottom:14px;color:#dfffff;font-size:16px;font-weight:700}
.dispatch-check{display:grid;place-items:center;width:30px;height:30px;flex:none;border-radius:50%;background:rgba(35,213,161,.14);border:1px solid rgba(47,230,177,.45);color:#5df0bd;font-size:18px;box-shadow:0 0 15px rgba(34,218,166,.13)}
.dispatch-subtitle{margin:0 0 13px;color:#79b9c3;font-size:11px;line-height:1.8}
.attendance-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0}
.attendance-item{padding:12px 6px;text-align:center;border:1px solid rgba(54,164,176,.22);border-radius:3px;background:rgba(7,42,56,.62)}
.attendance-item strong{display:block;font-size:25px;line-height:1.2;color:#e5fcff;font-variant-numeric:tabular-nums}
.attendance-item small{display:block;margin-top:5px;font-size:10px;color:#83b9c2}
.attendance-item.present strong{color:#4ce1b4}
.attendance-item.leave strong{color:#ffc56c}
.dispatch-resource-list{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}
.dispatch-resource-list span{padding:6px 9px;border:1px solid rgba(50,184,194,.2);border-radius:3px;background:rgba(8,56,70,.52);font-size:10px;color:#9edce0}
.dispatch-resource-list i{font-style:normal;color:#4fe1b7;margin-right:5px}
.dispatch-footnote{margin-top:13px;padding-top:10px;border-top:1px solid rgba(69,161,172,.18);font-size:10px;color:#7eafb8;line-height:1.8}


.metric-grid{gap:8px}
.metric{
  position:relative;min-height:68px;padding:10px 10px 9px;
  border:1px solid rgba(48,160,174,.23);border-radius:3px;
  background:linear-gradient(145deg,rgba(12,61,76,.54),rgba(5,31,45,.72));
  box-shadow:inset 0 1px 0 rgba(193,247,255,.035);
  overflow:hidden;transition:border-color .2s,transform .2s;
}
.metric:after{content:"";position:absolute;right:-16px;bottom:-23px;width:54px;height:54px;border:1px solid rgba(30,211,218,.11);border-radius:50%;box-shadow:0 0 0 7px rgba(30,211,218,.025)}
.metric:hover{transform:translateY(-1px);border-color:rgba(45,214,223,.48)}
.metric label{font-size:9px;color:#82b9c2;margin-bottom:8px;letter-spacing:.3px}
.metric strong{font-size:21px;line-height:1;color:#e3fcff;font-weight:700;font-variant-numeric:tabular-nums;text-shadow:0 0 12px rgba(31,215,225,.13)}
.metric em{font-size:9px;color:#5ed9dd}
.bar-row{margin:11px 1px;font-size:9px;color:#91c7ce;grid-template-columns:58px 1fr 31px}
.bar{height:6px;border-radius:8px;background:rgba(132,190,197,.13);box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}
.bar i{border-radius:8px;background:linear-gradient(90deg,#087e9e,#18d6d4 78%,#8fffe9);box-shadow:0 0 10px rgba(20,207,217,.46)}
.chart{height:124px;border:1px solid rgba(41,149,165,.15);border-radius:3px;background:linear-gradient(180deg,rgba(5,30,43,.24),rgba(5,23,35,.08));}
.chart-labels{font-size:8px;color:#659eaa;padding:4px 2px 0}
.ring-wrap{
  position:relative;padding:11px 10px;gap:13px;border:1px solid rgba(43,170,184,.22);
  border-radius:3px;background:linear-gradient(120deg,rgba(7,56,69,.52),rgba(5,29,42,.54));
}
.ring{width:82px;height:82px;background:conic-gradient(#24e5d9 0 93.8%,rgba(35,103,120,.48) 93.8% 100%);filter:drop-shadow(0 0 8px rgba(19,217,222,.16))}
.ring:after{inset:8px;background:radial-gradient(circle at 40% 35%,#123c49,#061b29 72%);border:1px solid rgba(89,212,218,.16)}
.ring b{font-size:18px;text-shadow:0 0 10px rgba(31,223,224,.32)}
.ring-info{font-size:9px;line-height:1.85;color:#91c7cf}
.ring-info strong{font-size:14px;color:#5ce6c0}
.camera{
  height:166px;border-radius:3px;border:1px solid rgba(54,196,208,.36);
  background:linear-gradient(180deg,#203f4b 0%,#365660 45%,#172e3b 46%,#091c29 100%);
  box-shadow:inset 0 0 26px rgba(0,0,0,.6),0 0 15px rgba(0,185,204,.07);
}
.camera:before{background-image:linear-gradient(rgba(74,176,186,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(74,176,186,.16) 1px,transparent 1px);background-size:20px 20px}
.camera:after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(transparent 48%,rgba(70,216,220,.08) 50%,transparent 52%);background-size:100% 7px;opacity:.38}
.cam-label{z-index:2;padding:4px 6px;top:8px;left:8px;border:1px solid rgba(255,105,117,.35);border-radius:2px;background:rgba(4,20,30,.68);font-size:8px}
.cam-time{z-index:2;padding:3px 5px;background:rgba(3,17,27,.68);border-radius:2px}
.alert{
  position:relative;display:flex;align-items:center;gap:7px;
  border:1px solid rgba(87,146,158,.15);border-left:2px solid #dba64a;border-radius:2px;
  background:linear-gradient(100deg,rgba(42,57,57,.38),rgba(8,34,47,.56));
  padding:8px 8px;margin:6px 0;font-size:9px;color:#b5dce0;line-height:1.5;
}
.alert:before{content:"";width:5px;height:5px;flex:none;border-radius:50%;background:#e9b04e;box-shadow:0 0 7px currentColor}
.alert.ok{border-left-color:#20c99a}.alert.ok:before{background:#28d9a8}
.alert.red{border-left-color:#ff6672;background:linear-gradient(100deg,rgba(91,33,43,.27),rgba(8,34,47,.56))}
.alert.red:before{background:#ff6672}
.bottom-card{border-radius:3px;background:linear-gradient(145deg,rgba(7,39,54,.97),rgba(3,22,34,.95));border-color:rgba(44,174,188,.34)}
.bottom-card label{letter-spacing:.5px}
.action{border-radius:3px;box-shadow:0 5px 16px rgba(0,0,0,.22);transition:.18s}
.action:hover{transform:translateY(-2px)}
.topbar{box-shadow:0 8px 28px rgba(0,0,0,.22)}
.brand{letter-spacing:3px}
.clock{padding:7px 10px;border:1px solid rgba(39,169,183,.22);border-radius:3px;background:rgba(4,34,47,.55);font-variant-numeric:tabular-nums}
@media(max-width:1100px){.panel{width:236px;padding:11px}.metric strong{font-size:18px}}
@media(max-width:760px){
  .panel{width:190px;padding:9px}
  .device{padding:6px;min-height:40px}
  .metric{min-height:58px;padding:8px}
  .metric strong{font-size:16px}
  .ring{width:65px;height:65px}
  .camera{height:130px}
}


.panel-summary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin:0 0 13px}
.panel-summary>div{min-width:0;padding:8px 3px 7px;text-align:center;border:1px solid rgba(51,164,177,.19);border-radius:3px;background:linear-gradient(145deg,rgba(13,61,75,.42),rgba(5,29,42,.58))}
.panel-summary b{display:block;font-size:16px;line-height:1.15;color:#d9fbff;font-variant-numeric:tabular-nums}
.panel-summary b span{font-size:10px;color:#6ddbdc}
.panel-summary small{display:block;margin-top:4px;font-size:7px;letter-spacing:0;color:#78abb5;white-space:nowrap}
.panel-summary .summary-green{color:#4ce0b4}
.panel-summary .summary-amber{color:#ffc56c}

.panel-summary .summary-cyan{color:#63e4e8}
.device.ready .dot{background:#39d9c0;box-shadow:0 0 9px rgba(57,217,192,.72)}
.device.ready .status{color:#65e3d1;background:rgba(27,177,157,.11)}
.device.running .status{color:#58e4b8}
.device.starting{border-color:rgba(255,196,96,.7)!important;background:linear-gradient(100deg,rgba(125,84,28,.22),rgba(9,44,57,.7))!important}
.device.starting .dot{background:#ffc56c;box-shadow:0 0 10px rgba(255,197,108,.85)}
.device.starting .status{color:#ffd18a;background:rgba(255,184,70,.12)}

.section-note{margin-left:auto;font-size:8px!important;color:#4e8995!important;letter-spacing:.8px!important}

.tool-card{padding:11px;border:1px solid rgba(49,190,203,.25);border-radius:3px;background:linear-gradient(145deg,rgba(10,51,65,.66),rgba(4,25,38,.82));box-shadow:inset 0 1px 0 rgba(195,247,255,.035)}
.tool-card-head{display:flex;align-items:center;justify-content:space-between;gap:8px;color:#d8fbff;font-size:11px}
.tool-card-head>div{display:flex;align-items:center;gap:7px}
.tool-live-dot{width:7px;height:7px;border-radius:50%;background:#45e0b1;box-shadow:0 0 9px #45e0b1}
.tool-station-tag{font-size:8px;color:#69aeb9;letter-spacing:1px}
.tool-signal-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:11px 0}
.tool-signal{display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 3px;border:1px solid rgba(88,151,163,.17);border-radius:3px;background:rgba(3,25,37,.56);opacity:.46;transition:.2s}
.tool-signal i{width:11px;height:11px;border-radius:50%;background:#263a43;box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)}
.tool-signal span{font-size:9px;color:#b9e2e7}.tool-signal small{font-size:7px;color:#6e9ea8;white-space:nowrap}
.tool-signal.active{opacity:1;transform:translateY(-1px);background:rgba(15,66,78,.55)}
#signalGreen.active{border-color:rgba(57,226,172,.5)}#signalGreen.active i{background:#32e0a5;box-shadow:0 0 12px #32e0a5}
#signalAmber.active{border-color:rgba(255,190,77,.55)}#signalAmber.active i{background:#ffbd4d;box-shadow:0 0 12px #ffbd4d}
#signalRed.active{border-color:rgba(255,91,102,.58)}#signalRed.active i{background:#ff5968;box-shadow:0 0 12px #ff5968}
.tool-coordinate{display:grid;grid-template-columns:1.45fr 1fr;gap:7px;margin:8px 0}
.tool-coordinate>div{padding:8px;border:1px solid rgba(60,148,161,.16);background:rgba(2,20,31,.5);min-width:0}
.tool-coordinate small{display:block;color:#6faab4;font-size:8px;margin-bottom:5px}
.tool-coordinate b{display:block;color:#dffaff;font-size:10px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.tool-event{min-height:34px;padding:7px 8px;border-left:2px solid #3cdbac;background:rgba(32,155,122,.08);color:#9bdacb;font-size:9px;line-height:1.6}
.tool-event.warning{border-left-color:#ffbd4d;background:rgba(166,117,32,.10);color:#f0cc8b}
.tool-event.triggered{border-left-color:#ff5968;background:rgba(157,43,55,.13);color:#ffb0b6}
.tool-actions{display:flex;gap:6px;margin-top:9px;flex-wrap:wrap}
.tool-actions button{flex:1;min-width:0;padding:7px 5px;border-radius:2px;font-size:8px;cursor:pointer}
.tool-demo-btn{border:1px solid rgba(38,212,205,.48);background:rgba(0,131,145,.22);color:#bdfaff}
.tool-cnc-btn{flex:1;min-width:92px;border:1px solid rgba(255,177,65,.62)!important;background:linear-gradient(120deg,rgba(117,72,18,.45),rgba(45,39,27,.72));color:#ffe0a0;padding:7px 5px;border-radius:2px;font-size:8px;font-weight:800;cursor:pointer}.tool-cnc-btn:hover{background:rgba(171,111,30,.45);box-shadow:0 0 14px rgba(255,180,65,.18)}
.tool-cnc-progress{margin:10px 0 4px;padding:10px;border:1px solid rgba(255,183,77,.25);border-radius:8px;background:linear-gradient(135deg,rgba(65,47,22,.32),rgba(9,32,43,.8))}.tool-cnc-progress[hidden]{display:none}.tool-cnc-progress-head{display:flex;justify-content:space-between;gap:10px;color:#c6dce0;font-size:10px}.tool-cnc-progress-head b{color:#ffd27c;font-variant-numeric:tabular-nums}.tool-cnc-track{height:6px;margin-top:8px;background:#183747;border-radius:9px;overflow:hidden}.tool-cnc-track i{display:block;width:0;height:100%;background:linear-gradient(90deg,#e69b35,#ffe09a);box-shadow:0 0 10px #e69b35;transition:width .15s}.tool-cnc-detail{margin-top:8px;color:#9bbbc4;font-size:10px;line-height:1.65}
.tool-beep-btn{border:1px solid rgba(117,152,164,.28);background:rgba(22,49,61,.58);color:#9ec7ce}
.tool-note{margin-top:8px;color:#648f99;font-size:7px;line-height:1.6}



/* ===== 面板精细化升级：层次、信息密度与可读性 ===== */
.panel{
  width:286px;padding:15px 15px 14px;
  background:
    linear-gradient(145deg,rgba(7,34,48,.96),rgba(3,17,29,.94) 62%,rgba(4,27,39,.96));
  border:1px solid rgba(49,210,221,.38);
  border-radius:3px;
  box-shadow:0 14px 38px rgba(0,0,0,.34),0 0 24px rgba(0,198,214,.09),inset 0 1px 0 rgba(180,250,255,.06);
  backdrop-filter:blur(14px);
}
.panel:before,.panel:after{width:48px;height:2px;background:linear-gradient(90deg,#1ce4e7,#1686a4);box-shadow:0 0 12px rgba(22,217,223,.7)}
.left,.right{top:86px;bottom:108px;scrollbar-width:thin;scrollbar-color:rgba(29,176,192,.55) transparent}
.panel-title{
  position:relative;font-size:14px;font-weight:700;letter-spacing:1.5px;
  padding:1px 0 12px 11px;margin-bottom:12px;
  border-bottom:1px solid rgba(49,190,203,.25);
  color:#e0fbff;text-shadow:0 0 12px rgba(34,209,222,.18)
}
.panel-title:before{content:"";position:absolute;left:0;top:2px;bottom:13px;width:3px;background:linear-gradient(180deg,#39f3ec,#167eaa);box-shadow:0 0 10px #13cbd8}
.panel-title span{font-size:8px;color:#6faeb9;letter-spacing:1.2px}
.section-label{
  margin:15px 0 8px;font-size:10px;font-weight:700;letter-spacing:1px;color:#8bdde3;
}
.section-label:before{width:4px;height:12px;border-radius:2px;box-shadow:0 0 9px #19dce2}
.device{
  position:relative;min-height:46px;padding:8px 9px;margin:5px 0;
  border:1px solid rgba(72,154,169,.18);border-radius:3px;
  background:linear-gradient(100deg,rgba(13,57,71,.50),rgba(7,34,48,.48));
  transition:background .18s,border-color .18s,transform .18s,box-shadow .18s;
}
.device:hover{transform:translateX(2px);border-color:rgba(42,219,226,.55);box-shadow:0 0 14px rgba(0,196,211,.10)}
.device.selected{
  border-color:rgba(44,235,229,.75);
  background:linear-gradient(100deg,rgba(0,144,158,.30),rgba(10,49,65,.72));
  box-shadow:inset 3px 0 0 #1de1df,0 0 16px rgba(0,196,211,.12);
}
.device>span{display:flex;align-items:center;min-width:0;font-size:10px}
.device .dot{width:7px;height:7px;flex:none;margin-right:9px}
.device b.status{font-size:9px;white-space:nowrap;padding:3px 6px;border-radius:2px;background:rgba(24,201,147,.10)}
.device b.status.warn{background:rgba(255,186,69,.12)}
.metric-grid{gap:8px}
.metric{
  position:relative;min-height:68px;padding:10px 10px 9px;
  border:1px solid rgba(48,160,174,.23);border-radius:3px;
  background:linear-gradient(145deg,rgba(12,61,76,.54),rgba(5,31,45,.72));
  box-shadow:inset 0 1px 0 rgba(193,247,255,.035);
  overflow:hidden;transition:border-color .2s,transform .2s;
}
.metric:after{content:"";position:absolute;right:-16px;bottom:-23px;width:54px;height:54px;border:1px solid rgba(30,211,218,.11);border-radius:50%;box-shadow:0 0 0 7px rgba(30,211,218,.025)}
.metric:hover{transform:translateY(-1px);border-color:rgba(45,214,223,.48)}
.metric label{font-size:9px;color:#82b9c2;margin-bottom:8px;letter-spacing:.3px}
.metric strong{font-size:21px;line-height:1;color:#e3fcff;font-weight:700;font-variant-numeric:tabular-nums;text-shadow:0 0 12px rgba(31,215,225,.13)}
.metric em{font-size:9px;color:#5ed9dd}
.bar-row{margin:11px 1px;font-size:9px;color:#91c7ce;grid-template-columns:58px 1fr 31px}
.bar{height:6px;border-radius:8px;background:rgba(132,190,197,.13);box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}
.bar i{border-radius:8px;background:linear-gradient(90deg,#087e9e,#18d6d4 78%,#8fffe9);box-shadow:0 0 10px rgba(20,207,217,.46)}
.chart{height:124px;border:1px solid rgba(41,149,165,.15);border-radius:3px;background:linear-gradient(180deg,rgba(5,30,43,.24),rgba(5,23,35,.08));}
.chart-labels{font-size:8px;color:#659eaa;padding:4px 2px 0}
.ring-wrap{
  position:relative;padding:11px 10px;gap:13px;border:1px solid rgba(43,170,184,.22);
  border-radius:3px;background:linear-gradient(120deg,rgba(7,56,69,.52),rgba(5,29,42,.54));
}
.ring{width:82px;height:82px;background:conic-gradient(#24e5d9 0 93.8%,rgba(35,103,120,.48) 93.8% 100%);filter:drop-shadow(0 0 8px rgba(19,217,222,.16))}
.ring:after{inset:8px;background:radial-gradient(circle at 40% 35%,#123c49,#061b29 72%);border:1px solid rgba(89,212,218,.16)}
.ring b{font-size:18px;text-shadow:0 0 10px rgba(31,223,224,.32)}
.ring-info{font-size:9px;line-height:1.85;color:#91c7cf}
.ring-info strong{font-size:14px;color:#5ce6c0}
.camera{
  height:166px;border-radius:3px;border:1px solid rgba(54,196,208,.36);
  background:linear-gradient(180deg,#203f4b 0%,#365660 45%,#172e3b 46%,#091c29 100%);
  box-shadow:inset 0 0 26px rgba(0,0,0,.6),0 0 15px rgba(0,185,204,.07);
}
.camera:before{background-image:linear-gradient(rgba(74,176,186,.16) 1px,transparent 1px),linear-gradient(90deg,rgba(74,176,186,.16) 1px,transparent 1px);background-size:20px 20px}
.camera:after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(transparent 48%,rgba(70,216,220,.08) 50%,transparent 52%);background-size:100% 7px;opacity:.38}
.cam-label{z-index:2;padding:4px 6px;top:8px;left:8px;border:1px solid rgba(255,105,117,.35);border-radius:2px;background:rgba(4,20,30,.68);font-size:8px}
.cam-time{z-index:2;padding:3px 5px;background:rgba(3,17,27,.68);border-radius:2px}
.alert{
  position:relative;display:flex;align-items:center;gap:7px;
  border:1px solid rgba(87,146,158,.15);border-left:2px solid #dba64a;border-radius:2px;
  background:linear-gradient(100deg,rgba(42,57,57,.38),rgba(8,34,47,.56));
  padding:8px 8px;margin:6px 0;font-size:9px;color:#b5dce0;line-height:1.5;
}
.alert:before{content:"";width:5px;height:5px;flex:none;border-radius:50%;background:#e9b04e;box-shadow:0 0 7px currentColor}
.alert.ok{border-left-color:#20c99a}.alert.ok:before{background:#28d9a8}
.alert.red{border-left-color:#ff6672;background:linear-gradient(100deg,rgba(91,33,43,.27),rgba(8,34,47,.56))}
.alert.red:before{background:#ff6672}
.bottom-card{border-radius:3px;background:linear-gradient(145deg,rgba(7,39,54,.97),rgba(3,22,34,.95));border-color:rgba(44,174,188,.34)}
.bottom-card label{letter-spacing:.5px}
.action{border-radius:3px;box-shadow:0 5px 16px rgba(0,0,0,.22);transition:.18s}
.action:hover{transform:translateY(-2px)}
.topbar{box-shadow:0 8px 28px rgba(0,0,0,.22)}
.brand{letter-spacing:3px}
.clock{padding:7px 10px;border:1px solid rgba(39,169,183,.22);border-radius:3px;background:rgba(4,34,47,.55);font-variant-numeric:tabular-nums}
@media(max-width:1100px){.panel{width:236px;padding:11px}.metric strong{font-size:18px}}
@media(max-width:760px){
  .panel{width:190px;padding:9px}
  .device{padding:6px;min-height:40px}
  .metric{min-height:58px;padding:8px}
  .metric strong{font-size:16px}
  .ring{width:65px;height:65px}
  .camera{height:130px}
}


/* ===== 自动对刀仿真工作站：独立窗口与机床细节 ===== */
.tool-demo-mask{position:fixed;inset:0;z-index:10050;display:none;align-items:center;justify-content:center;padding:18px;background:rgba(0,7,13,.90);backdrop-filter:blur(10px)}
.tool-demo-mask.show{display:flex}
.tool-demo-window{width:min(1280px,98vw);max-height:96vh;overflow:auto;border:1px solid rgba(53,214,229,.58);border-radius:13px;background:linear-gradient(145deg,#0a2332,#06131e 68%,#0a1c29);box-shadow:0 25px 90px #000b,0 0 38px #05aabd26;color:#e7fbff}
.tool-demo-header{padding:16px 20px 12px;border-bottom:1px solid #1d5362;display:flex;justify-content:space-between;align-items:center}
.tool-demo-kicker{font-size:9px;letter-spacing:2px;color:#42d4df;font-weight:800}
.tool-demo-header h2{font-size:20px;margin:5px 0;color:#e8fcff;letter-spacing:1px}
.tool-demo-header p{font-size:10px;color:#80aebb;margin:0}
.tool-demo-close{width:34px;height:34px;border:1px solid #376979;border-radius:7px;background:#102e3d;color:#d7faff;font-size:18px;cursor:pointer}
 .tool-demo-launchbar{display:flex;align-items:center;gap:10px;margin:10px 22px 0;padding:9px 12px;border:1px solid rgba(58,151,170,.22);border-radius:6px;background:rgba(7,28,39,.92)}
 .tool-demo-launch-label{font-size:10px;color:#82aeb8;letter-spacing:1px;margin-right:auto}
 .tool-demo-launchbar button{border-radius:5px;padding:9px 15px;font-size:11px;font-weight:700;cursor:pointer;transition:.18s}
 .tool-launch-probe{border:1px solid rgba(51,213,192,.48);background:rgba(15,115,111,.24);color:#b8fff0}
 .tool-launch-cnc{border:1px solid rgba(245,177,73,.62);background:rgba(139,91,25,.28);color:#ffe0a1}
 .tool-demo-launchbar button:hover:not(:disabled){filter:brightness(1.25);box-shadow:0 0 14px rgba(60,205,213,.14)}
 .tool-demo-launchbar button:disabled{opacity:.45;cursor:not-allowed}
.tool-demo-statusbar{margin:12px 20px 0;padding:9px 12px;background:#0b2b3a;border:1px solid #1c5666;border-radius:6px;display:flex;align-items:center;gap:9px;font-size:11px}
.tool-demo-live{width:8px;height:8px;border-radius:50%;background:#42e1b2;box-shadow:0 0 12px #42e1b2}
.tool-demo-step{margin-left:auto;color:#68b6c3;font-size:9px;letter-spacing:1px}
.tool-demo-main{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(270px,.8fr);gap:12px;padding:12px 20px}
.tool-demo-visual,.tool-demo-side{min-width:0;border:1px solid #214c5b;border-radius:8px;background:linear-gradient(145deg,#0a1d2a,#071722);padding:12px}
.tool-visual-label,.tool-demo-label{font-size:10px;letter-spacing:1px;color:#83c2cd;margin-bottom:9px;font-weight:700}
.tool-machine-toolbar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:9px}
.tool-machine-toolbar .tool-visual-label{margin:0}
.tool-guard-toggle{flex:none;border:1px solid rgba(77,190,207,.55);border-radius:5px;padding:7px 11px;background:linear-gradient(135deg,#153c4b,#0b2635);color:#c9faff;font-size:10px;letter-spacing:.3px;cursor:pointer;transition:.2s}
.tool-guard-toggle:hover{border-color:#49e0e7;background:linear-gradient(135deg,#176174,#103748);box-shadow:0 0 12px #19cddd33}
.tool-guard-toggle.removed{border-color:#d99a45;color:#ffd99b;background:linear-gradient(135deg,#49351d,#2a251e)}
.tool-guard-state{font-size:9px;color:#70b8c2;margin-left:6px}
.tool-machine-scene{height:clamp(250px,42vh,420px);position:relative;overflow:hidden;border:1px solid #244c5b;border-radius:6px;background:linear-gradient(180deg,#142c39 0%,#0b202d 56%,#07151e 100%);perspective:900px}
.tool-machine-scene:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,transparent 49.8%,#27536344 50%,transparent 50.2%),repeating-linear-gradient(0deg,transparent 0 31px,#31546522 32px),linear-gradient(180deg,#b4c6cc12,transparent 48%);pointer-events:none}
.machine-backwall{position:absolute;left:13%;right:13%;top:7%;height:70%;border:9px solid #738b95;border-bottom:0;border-radius:8px 8px 0 0;background:linear-gradient(90deg,#142b37,#263d49 48%,#132936);box-shadow:inset 0 0 35px #0009,0 0 0 2px #d1e0e322}
.machine-window{position:absolute;left:24%;right:24%;top:15%;height:53%;border:7px solid #8499a0;background:linear-gradient(145deg,#0a1720,#1a3542 55%,#07151e);box-shadow:inset 0 0 24px #000,0 0 8px #7eb1bd33}
.machine-window:after{content:"";position:absolute;inset:7px;background:repeating-linear-gradient(90deg,transparent 0 48px,#6b899322 49px 50px),linear-gradient(135deg,#18374688,#07151e88)}
.machine-base{position:absolute;left:7%;right:7%;bottom:7%;height:18%;background:linear-gradient(180deg,#6e8790,#263e4a 35%,#111f29 100%);border:1px solid #9aadb2;clip-path:polygon(4% 0,96% 0,100% 78%,92% 100%,8% 100%,0 78%);box-shadow:0 13px 18px #0009}
.machine-table{position:absolute;left:26%;right:17%;bottom:22%;height:13%;background:linear-gradient(180deg,#c3d0d1,#627983 45%,#263c47);border:1px solid #c0d0d2;transform:skewX(-7deg);box-shadow:0 8px 10px #0008}
.machine-table:before{content:"";position:absolute;left:5%;right:5%;top:24%;height:5px;background:repeating-linear-gradient(90deg,#243945 0 9px,#9aabb0 10px 12px)}
.machine-workpiece{position:absolute;left:49%;bottom:36%;width:18%;height:9%;border-radius:3px;background:linear-gradient(145deg,#e0e7e5,#83979c 48%,#d7e0df);border:1px solid #e9f3f1;box-shadow:0 0 15px #7bd7e333;transform:skewX(-8deg)}
.machine-workpiece:before{content:"";position:absolute;inset:20% 8%;background:radial-gradient(circle at 20% 50%,#233b47 0 4px,transparent 5px),radial-gradient(circle at 50% 50%,#233b47 0 4px,transparent 5px),radial-gradient(circle at 80% 50%,#233b47 0 4px,transparent 5px)}
.tool-spindle{position:absolute;z-index:4;top:9%;left:55%;width:76px;height:105px;transform:translateX(-50%);background:linear-gradient(90deg,#344b56,#c4d1d2 24%,#718890 55%,#263e49);border:1px solid #b6c7c9;border-radius:5px 5px 3px 3px;box-shadow:0 8px 20px #0009}
.tool-spindle-cap{height:16px;background:linear-gradient(90deg,#314752,#d5e0df,#405964);border-radius:4px 4px 0 0}
.tool-bit{position:absolute;left:33px;top:103px;width:10px;height:90px;background:linear-gradient(90deg,#627b83,#f0f4ef 45%,#637c84);border-radius:0 0 2px 2px;transform-origin:top;transition:height .5s ease,transform .5s ease}
.tool-tip{position:absolute;left:35px;top:190px;width:7px;height:10px;background:#e9ffff;clip-path:polygon(0 0,100% 0,50% 100%);filter:drop-shadow(0 0 5px #65eaff)}
.tool-setter{position:absolute;z-index:3;left:51%;bottom:23%;width:90px;height:48px;text-align:center}
.tool-setter-top{height:9px;background:linear-gradient(90deg,#d9e5e4,#637d86,#e8f0ed);border:1px solid #e4f0ef;border-radius:2px;box-shadow:0 0 13px #57d7e855}
.tool-setter-body{margin:auto;width:65px;height:31px;background:linear-gradient(90deg,#253d49,#a1b4b6 50%,#263f4b);border:1px solid #9eb4b8;border-top:0}
.tool-setter span{font-size:8px;color:#83b9c3;letter-spacing:1px}
.tool-travel-line{position:absolute;top:19%;left:61%;width:18%;height:1px;background:#4c9eae88}
.tool-travel-line i{display:block;width:7px;height:7px;border-radius:50%;background:#4ce2b5;box-shadow:0 0 9px currentColor;transform:translate(0,-3px);transition:all .7s}
.tool-contact-glow{position:absolute;left:55%;bottom:32%;width:80px;height:20px;transform:translateX(-50%);border-radius:50%;background:transparent;transition:.35s}
.tool-contact-glow.triggered{background:#ff536744;box-shadow:0 0 26px #ff536799}
.machine-readout{position:absolute;right:10px;top:10px;z-index:5;padding:8px 10px;background:#06131ddc;border:1px solid #2a6070;border-radius:5px;color:#86bdc7;font-size:9px;line-height:1.8;min-width:120px}
.machine-readout b{color:#d8ffff;font-size:11px;font-variant-numeric:tabular-nums}
.machine-axis-tag{position:absolute;left:10px;bottom:10px;z-index:5;color:#72b5c0;font-size:9px;letter-spacing:1px}
.tool-distance-row{display:flex;justify-content:space-between;margin:10px 1px 6px;color:#8baeb9;font-size:10px}
.tool-distance-row b{font-size:14px;color:#eafcff;font-variant-numeric:tabular-nums}
.tool-distance-track{height:5px;background:#173444;border-radius:8px;overflow:hidden}
.tool-distance-track i{display:block;width:100%;height:100%;background:linear-gradient(90deg,#43dfb0,#f2b84c,#ff586a);border-radius:8px;transition:width .7s}
.tool-demo-caption{font-size:10px;color:#a9c7cf;line-height:1.6;margin-top:9px;min-height:30px}
.tool-demo-lamps{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-bottom:14px}
.demo-lamp{padding:9px 3px;text-align:center;border:1px solid #2b4b58;border-radius:6px;background:#0c2633;opacity:.5}
.demo-lamp i{display:block;width:14px;height:14px;margin:0 auto 5px;border-radius:50%;background:#42545b;border:2px solid #71818a}
.demo-lamp span{display:block;font-size:10px;color:#d9eef1;font-weight:700}
.demo-lamp small{display:block;font-size:8px;color:#7e9eaa;margin-top:3px}
.demo-lamp.active{opacity:1}
.demo-lamp.green.active i{background:#43e1ad;box-shadow:0 0 14px #43e1ad;border-color:#b5ffe4}
.demo-lamp.amber.active i{background:#ffbd4e;box-shadow:0 0 14px #ffbd4e;border-color:#ffe4a9}
.demo-lamp.red.active i{background:#ff5367;box-shadow:0 0 14px #ff5367;border-color:#ffc0c7}
.demo-coordinate-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.demo-coordinate-grid>div{padding:9px 6px;border-radius:5px;background:#0b2a3a;border:1px solid #315261}
.demo-coordinate-grid small{display:block;color:#7fa6b2;font-size:8px;margin-bottom:6px}
.demo-coordinate-grid b{font-size:12px;color:#e8fbff;font-variant-numeric:tabular-nums}
.demo-coordinate-grid em{font-style:normal;font-size:8px;color:#7b9ca8;margin-left:2px}
.demo-offset-card{margin-top:8px;padding:10px;border-radius:6px;border:1px solid #277b6a;background:#12473b33}
.demo-offset-card small,.demo-offset-card span{display:block;color:#81aaa9;font-size:8px}
.demo-offset-card strong{display:block;margin:5px 0;color:#65e6bc;font-size:16px}
.tool-demo-timeline{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;padding:0 20px 12px}
.demo-stage{display:flex;align-items:center;gap:7px;color:#6f929f;font-size:9px;padding:7px;border-bottom:2px solid #183746}
.demo-stage i{font-style:normal;width:20px;height:20px;border-radius:50%;display:grid;place-items:center;background:#173747;color:#8bb5c0;font-size:8px}
.demo-stage.active{color:#dffaff;border-color:#35cbd9}.demo-stage.active i{background:#1c7180;color:#fff;box-shadow:0 0 10px #20b6c9}
.tool-demo-footer{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:12px 20px;border-top:1px solid #214b5a}
.tool-demo-footnote{font-size:9px;color:#7195a2}
.tool-demo-restart{border:1px solid #28bfd0;background:linear-gradient(135deg,#11788b,#0d5368);color:#eaffff;padding:9px 16px;border-radius:6px;font-weight:700;cursor:pointer}
.tool-demo-restart:disabled{opacity:.55;cursor:wait}
.tool-demo-report{margin:0 20px 14px;padding:10px 13px;border:1px solid #45c99c66;border-radius:7px;background:#196d502e}
.tool-demo-report[hidden]{display:none}.tool-demo-report b{display:block;color:#62e8b7;font-size:12px}.tool-demo-report span{display:block;color:#9bc8bc;font-size:9px;margin-top:4px}
.demo-manual{display:flex;gap:6px;align-items:center;flex-wrap:wrap;padding:0 20px 12px}
.demo-manual label{font-size:9px;color:#7fb8c2;margin-right:3px}
.demo-jog{border:1px solid #326779;background:#0b2d3d;color:#c8faff;border-radius:4px;padding:6px 9px;font-size:9px;cursor:pointer}
.demo-jog:hover{border-color:#31d6e3;background:#105064}
.demo-feed{display:flex;align-items:center;gap:8px;margin-left:auto;font-size:9px;color:#8bbbc4}
.demo-feed input{width:105px;accent-color:#20d4dc}
@media(max-width:760px){.tool-demo-mask{padding:5px}.tool-demo-window{max-height:99vh}.tool-demo-main{grid-template-columns:1fr;padding:8px}.tool-demo-header{padding:11px}.tool-demo-header h2{font-size:16px}.tool-demo-statusbar{margin:8px 9px 0}.tool-demo-timeline{padding:0 9px 9px}.tool-demo-footer{padding:9px}.demo-manual{padding:0 9px 9px}.tool-machine-scene{height:250px}.machine-readout{font-size:8px;min-width:100px}}

/* 高保真对刀仿真窗口 */
.tool-demo-mask{padding:2vh 2vw!important;background:rgba(0,5,10,.92)!important;backdrop-filter:blur(15px)}
.tool-demo-window{width:min(1500px,97vw)!important;height:96vh!important;max-height:96vh!important;overflow:auto!important;border-radius:12px!important;background:linear-gradient(145deg,#091a27,#06121d 65%,#0a1c29)!important}
.tool-demo-header{padding:15px 22px 12px!important}
.tool-demo-header h2{font-size:20px!important}
.tool-demo-statusbar{margin:10px 22px 0!important}
.tool-demo-main{grid-template-columns:minmax(0,1.9fr) minmax(280px,.72fr)!important;gap:13px!important;padding:12px 22px!important}
.tool-demo-visual,.tool-demo-side{padding:12px!important}
.tool-machine-scene.tool3d-scene{height:clamp(420px,58vh,680px)!important;min-height:420px!important;background:radial-gradient(ellipse at 50% 55%,#263b47 0%,#101f2a 48%,#06121c 100%)!important;position:relative!important;border:1px solid rgba(113,176,190,.28)!important}
#tool3DCanvas{width:100%!important;height:100%!important;display:block!important;touch-action:none}
.tool3d-hud{position:absolute;left:12px;right:12px;top:10px;display:flex;justify-content:space-between;pointer-events:none;color:#cdeaf0;font-size:9px;letter-spacing:1px;text-shadow:0 2px 5px #000}
.hud-live{display:inline-block;width:6px;height:6px;border-radius:50%;background:#35e0ad;box-shadow:0 0 9px #35e0ad;margin-right:6px}
.tool3d-axis-readout{position:absolute;right:10px;top:42px;width:190px;padding:10px 12px;background:rgba(4,18,28,.88);border:1px solid rgba(81,167,185,.38);border-radius:7px;color:#86b7c2;font-size:9px;line-height:1.5;pointer-events:none;box-shadow:0 8px 24px #0007}
.axis-readout-title{font-size:9px;letter-spacing:1px;color:#b9e8ed;margin-bottom:7px}
.axis-value{display:grid;grid-template-columns:18px 1fr auto 18px;align-items:center;gap:4px;padding:5px 0;border-top:1px solid #ffffff12}
.axis-value i{font-style:normal;font-size:13px;font-weight:900}
.axis-value span{font-size:8px;color:#8daeb8}
.axis-value b{font-size:12px;font-variant-numeric:tabular-nums;color:#e4fbff}
.axis-value em{font-style:normal;font-size:8px;color:#82aab4}
.axis-x i{color:#58aaff}.axis-y i{color:#ffad45}.axis-z i{color:#ff5656}
.axis-rpm{padding-top:6px;margin-top:4px;border-top:1px solid #ffffff18;color:#91b5c0}
.axis-rpm b{color:#e4fbff}
.tool3d-axis-legend{position:absolute;left:12px;top:42px;display:flex;gap:7px;flex-wrap:wrap;padding:7px 9px;border:1px solid #6b9eaa55;border-radius:6px;background:#061824d9;color:#d7edf1;font-size:9px;pointer-events:none}
.tool3d-axis-legend span{display:flex;align-items:center;gap:4px;white-space:nowrap}
.axis-dot{width:8px;height:8px;border-radius:50%;display:inline-block}
.axis-x-dot{background:#58aaff;box-shadow:0 0 8px #58aaff}.axis-y-dot{background:#ffad45;box-shadow:0 0 8px #ffad45}.axis-z-dot{background:#ff5656;box-shadow:0 0 8px #ff5656}
.tool3d-help{position:absolute;left:11px;bottom:10px;font-size:9px;color:#9bbcc5;background:rgba(4,17,26,.7);padding:5px 8px;border-radius:3px;pointer-events:none}
.tool3d-crosshair{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);font-size:18px;color:rgba(106,221,230,.18);pointer-events:none}
.tool-demo-visual{min-width:0}
.tool-demo-side{display:flex;flex-direction:column;gap:8px}
.tool-demo-lamps{margin-bottom:5px}
.demo-coordinate-grid>div{padding:9px 7px}
.demo-offset-card{margin-top:2px}
.tool-demo-timeline{padding:0 22px 12px}
.demo-stage{padding:7px 8px}
.tool-demo-controls{display:grid!important;grid-template-columns:.8fr 1fr 1fr 1fr 1fr;gap:10px!important;align-items:end;padding:10px 22px!important;border-top:1px solid rgba(115,195,210,.10)}
.tool-control-group{display:flex;align-items:center;gap:6px;flex-wrap:wrap;min-width:0}
.tool-control-group>label{width:100%;font-size:9px;color:#8bb5c1;margin-bottom:1px}
.tool-control-group label b{float:right;color:#4fe1d1}
.demo-jog{border:1px solid rgba(100,164,178,.3);background:rgba(13,43,57,.8);color:#c9f6fa;padding:8px 10px;border-radius:4px;font-size:10px;cursor:pointer}
.demo-jog:hover{border-color:#2ad9df;background:rgba(0,119,139,.35)}
.demo-jog.primary{border-color:rgba(39,216,192,.55);background:rgba(15,111,103,.32)}
.tool-feed-group input{width:100%;accent-color:#20d5d7}
.tool-feed-scale{display:flex;width:100%;justify-content:space-between;color:#628d99;font-size:8px}
.tool-demo-footer{padding:10px 22px!important}
.tool-demo-report{margin:0 22px 12px!important}
/* 对刀监控布局：安全距离、动作说明与阶段进度统一收纳到右侧信号灯面板 */
.tool-demo-main{align-items:stretch!important}
.tool-demo-visual{min-width:0}
.tool-demo-side{height:100%;min-height:100%;display:flex;flex-direction:column;gap:8px;overflow:visible}
.tool-demo-side .tool-demo-data-panel{margin-top:0;flex:none}
.tool-demo-side .tool-return-panel{margin-top:2px;padding:11px 12px;flex:none}
.tool-demo-side .tool-return-head{font-size:10px;gap:6px}
.tool-demo-side .tool-return-head b{font-size:13px}
.tool-demo-side .tool-return-message{font-size:10px;margin-top:7px}
.tool-demo-side .tool-demo-caption{margin-top:0;min-height:0;padding:2px 2px 5px;font-size:10px;line-height:1.55}
.tool-demo-side-timeline{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:7px 0 0;margin-top:auto;border-top:1px solid rgba(115,195,210,.13)}
.tool-demo-side-timeline .demo-stage{min-width:0;padding:8px 6px;font-size:9px;gap:6px;border:1px solid rgba(55,137,153,.22);border-radius:6px;background:rgba(9,37,51,.48)}
.tool-demo-side-timeline .demo-stage i{width:20px;height:20px;flex:none}
.tool-demo-side-timeline .demo-stage span{white-space:nowrap}
@media(max-width:900px){
 .tool-demo-side{height:auto;min-height:0}
 .tool-demo-side-timeline{grid-template-columns:repeat(4,minmax(0,1fr));margin-top:4px}
 .tool-demo-side-timeline .demo-stage{justify-content:center;padding:6px 3px;font-size:8px;gap:4px}
 .tool-demo-side-timeline .demo-stage span{white-space:normal}
}

@media(max-width:1100px){.tool-demo-controls{grid-template-columns:repeat(2,minmax(0,1fr))!important}}\n@media(max-width:900px){.tool-demo-mask{padding:4px!important}.tool-demo-window{width:99vw!important;height:98vh!important;max-height:98vh!important}.tool-demo-main{grid-template-columns:1fr!important;padding:8px 12px!important}.tool-machine-scene.tool3d-scene{height:48vh!important;min-height:320px!important}.tool-demo-controls{grid-template-columns:1fr!important;padding:9px 12px!important}.tool-demo-timeline{padding:0 12px 10px!important}.tool-demo-footer{padding:9px 12px!important}}

/* ===== 学生真实操作检测：主屏成绩总览与独立报告 ===== */
.student-top-btn{border-color:rgba(67,225,184,.62)!important;color:#9fffe0!important;background:rgba(17,120,94,.18)!important}
.student-top-btn:hover{background:rgba(17,150,112,.32)!important}
.bottom{grid-template-columns:1.15fr .85fr .8fr .8fr .8fr .8fr 1.05fr!important}
.student-bottom-card strong{color:#6cebd0!important}
.student-bottom-card small{display:inline-block}
.student-report-mask,.student-connect-mask{position:fixed;inset:0;z-index:12000;display:none;align-items:center;justify-content:center;padding:22px;background:rgba(1,8,16,.86);backdrop-filter:blur(12px)}
.student-report-mask.show,.student-connect-mask.show{display:flex}
.student-report-window,.student-connect-window{width:min(1120px,96vw);max-height:92vh;overflow:auto;border:1px solid rgba(54,218,222,.42);border-radius:12px;background:linear-gradient(145deg,#0b2231,#061521 72%,#0a1d2b);box-shadow:0 28px 100px rgba(0,0,0,.7),0 0 38px rgba(24,200,215,.12);color:#e8fbff}
.student-report-head,.student-connect-head{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:19px 22px;border-bottom:1px solid rgba(94,188,201,.18)}
.student-report-head h2,.student-connect-head h2{margin:0;color:#eaffff;font-size:19px;letter-spacing:1px}
.student-report-head p,.student-connect-head p{margin:5px 0 0;color:#7faeb9;font-size:10px}
.student-report-close{width:34px;height:34px;border:1px solid rgba(150,207,218,.22);border-radius:7px;background:#102d3d;color:#bceaf0;cursor:pointer}
.student-report-content{padding:18px 22px 22px}
.student-report-table tbody tr{cursor:pointer}.student-report-table tbody tr.selected{background:rgba(20,205,190,.18)!important;outline:1px solid rgba(44,224,211,.42)}
.student-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin-bottom:16px}
.student-kpi{padding:12px;border:1px solid rgba(64,177,190,.2);border-radius:7px;background:rgba(7,40,54,.65)}
.student-kpi small{display:block;color:#7daeb8;font-size:10px}
.student-kpi strong{display:block;margin-top:6px;color:#75f0d0;font-size:23px;font-variant-numeric:tabular-nums}
.student-feed-status{display:flex;align-items:center;gap:8px;margin:0 0 13px;padding:10px 12px;border:1px solid rgba(64,177,190,.22);border-radius:7px;background:rgba(5,34,47,.62);color:#91c4ce;font-size:11px}
.student-feed-status i{width:8px;height:8px;flex:none;border-radius:50%;background:#899da4}
.student-feed-status.connected i{background:#45e0b1;box-shadow:0 0 10px #45e0b1}
.student-feed-status.error i{background:#ff6575;box-shadow:0 0 10px #ff6575}
.student-report-table-wrap{overflow:auto;border:1px solid rgba(64,177,190,.2);border-radius:7px}
.student-report-table{width:100%;border-collapse:collapse;min-width:760px;font-size:11px}
.student-report-table th{padding:11px 10px;text-align:left;color:#83cbd3;background:rgba(13,59,73,.62);font-weight:700}
.student-report-table td{padding:10px;border-top:1px solid rgba(84,153,166,.13);color:#c2e4e9}
.student-report-table tbody tr{cursor:pointer}
.student-report-table tbody tr:hover{background:rgba(17,113,126,.18)}
.student-score{color:#69edc5!important;font-weight:800;font-variant-numeric:tabular-nums}
.student-pass{color:#59e3b7!important}.student-fail{color:#ff8994!important}.student-pending{color:#f4c36e!important}
.student-empty{padding:28px 14px;text-align:center;color:#759eaa;font-size:12px;line-height:1.9}
.student-detail{margin-top:14px;padding:14px;border:1px solid rgba(60,185,195,.2);border-radius:7px;background:rgba(5,31,44,.72)}
.student-report-table tbody tr{transition:background .18s ease,box-shadow .18s ease}
.student-report-table tbody tr:hover{background:rgba(17,113,126,.2)}
.student-report-table tbody tr.selected{background:rgba(20,205,190,.16)!important;box-shadow:inset 3px 0 0 #42e5d0}
.student-detail{min-height:142px;transition:opacity .18s ease,transform .18s ease;transform-origin:top center}
.student-detail.detail-enter{animation:studentDetailIn .24s ease both}
.student-step-card{transition:transform .16s ease,border-color .16s ease,background .16s ease}
.student-step-card:hover{transform:translateY(-2px);border-color:rgba(76,220,205,.42);background:rgba(10,60,72,.72)}
@keyframes studentDetailIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}

.student-detail h3{margin:0 0 10px;color:#d9fbff;font-size:13px}
.student-detail-title{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:10px}
.student-detail-title h3{margin:0}
.student-detail-total{color:#65efd0;font-size:14px;font-variant-numeric:tabular-nums}
.student-detail-meta{margin-top:10px;color:#729eaa;font-size:10px}

.student-detail-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:7px}
.student-step-card{padding:10px 8px;border:1px solid rgba(76,160,174,.17);border-radius:6px;background:rgba(10,46,59,.58)}
.student-step-card b{display:block;font-size:10px;color:#b9e5e9}
.student-step-card span{display:block;margin-top:7px;font-size:10px}
.student-connect-body{padding:20px 22px 22px}
.student-connect-body label{display:block;margin:0 0 7px;color:#9ccbd2;font-size:11px}
.student-connect-body input{width:100%;padding:12px;border:1px solid rgba(64,185,199,.35);border-radius:6px;outline:none;background:#061b29;color:#eaffff;font-size:12px}
.student-connect-help{margin:13px 0;padding:12px;border:1px solid rgba(65,172,184,.18);border-radius:6px;background:rgba(6,36,49,.62);color:#86aeb8;font-size:10px;line-height:1.8}
.student-connect-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:16px}
.student-connect-actions button{padding:9px 15px;border:1px solid rgba(62,205,207,.4);border-radius:5px;background:rgba(8,105,119,.3);color:#cfffff;cursor:pointer}
.student-connect-actions button.primary{background:linear-gradient(120deg,#117e88,#0c5367);border-color:#24cbd1}
.student-report-open{border:1px solid rgba(65,224,181,.5)!important;background:rgba(18,112,89,.25)!important;color:#b8ffe8!important}
.student-practical-entry{border:1px solid rgba(57,232,187,.75)!important;background:linear-gradient(110deg,rgba(8,133,111,.42),rgba(4,70,83,.72))!important;color:#caffef!important;font-weight:700;box-shadow:0 0 12px rgba(28,220,180,.12)}
.student-practical-entry:hover{background:rgba(8,155,126,.55)!important;box-shadow:0 0 16px rgba(28,220,180,.28)}
@media(max-width:900px){.student-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.student-detail-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.bottom{grid-template-columns:repeat(4,minmax(0,1fr))!important;height:auto!important}.student-report-mask,.student-connect-mask{padding:7px}.student-report-window,.student-connect-window{max-height:98vh}}


/* 登录层：保留原数字孪生场景在底层显示，并通过毛玻璃遮罩模糊背景 */
#dt-login-mask{position:fixed;inset:0;z-index:999999;display:flex;align-items:center;justify-content:center;padding:22px;background:rgba(1,12,24,.48);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}
#dt-login-card{width:min(430px,94vw);padding:34px 32px 28px;border:1px solid rgba(48,224,239,.38);border-radius:18px;background:linear-gradient(145deg,rgba(5,29,48,.96),rgba(3,17,32,.94));box-shadow:0 0 48px rgba(0,214,235,.16),0 24px 80px rgba(0,0,0,.48);color:#e8fbff}
#dt-login-card .dt-login-kicker{margin:0 0 9px;color:#38dce8;font-size:11px;letter-spacing:3px;text-align:center}
#dt-login-card h1{margin:0 0 8px;text-align:center;font-size:25px;font-weight:700;letter-spacing:2px;color:#f0fdff}
#dt-login-card .dt-login-sub{margin:0 0 27px;text-align:center;color:#8dbbc8;font-size:12px;letter-spacing:1px}
#dt-login-card label{display:block;margin:15px 0 7px;color:#b9dce5;font-size:13px}
#dt-login-card input{display:block;width:100%;height:44px;padding:0 13px;border:1px solid rgba(83,174,194,.38);border-radius:8px;outline:none;background:rgba(1,13,25,.82);color:#effcff;font-size:14px}
#dt-login-card input:focus{border-color:#27dbe7;box-shadow:0 0 0 3px rgba(39,219,231,.12)}
#dt-login-submit{width:100%;height:45px;margin-top:23px;border:0;border-radius:8px;background:linear-gradient(90deg,#087eaa,#10bfc9);color:white;font-size:15px;font-weight:700;letter-spacing:3px;cursor:pointer}
#dt-login-submit:hover{filter:brightness(1.12)}
#dt-login-error{min-height:19px;margin:11px 0 0;text-align:center;color:#ff8e8e;font-size:12px}
#dt-login-foot{margin:16px 0 0;text-align:center;color:#668b99;font-size:11px}
#dt-current-role{display:inline-block;margin-left:12px;padding:3px 9px;border:1px solid rgba(39,219,231,.45);border-radius:12px;color:#7cebf0;font-size:11px;vertical-align:middle}
#dt-logout-btn{display:inline-block;margin-left:7px;padding:4px 9px;border:1px solid rgba(255,173,85,.42);border-radius:12px;background:rgba(255,145,55,.1);color:#ffc078;font-size:10px;cursor:pointer;vertical-align:middle}#dt-logout-btn:hover{background:rgba(255,145,55,.22)}
@media(max-width:520px){#dt-login-card{padding:27px 22px}}

#teacherResourceUpdateBtn{float:right;margin-top:-5px;padding:5px 9px;border:1px solid rgba(35,218,226,.55);border-radius:5px;background:rgba(0,135,150,.22);color:#8ffaff;font-size:9px;cursor:pointer}
#teacherResourceUpdateBtn:hover{background:rgba(0,175,190,.34);box-shadow:0 0 10px rgba(25,220,230,.2)}
#dispatchTaskBtn.role-disabled{opacity:.38!important;filter:grayscale(.7);cursor:not-allowed!important;pointer-events:none!important}
#resourceUpdateMask{display:none;position:fixed;z-index:100000;inset:0;align-items:center;justify-content:center;padding:18px;background:rgba(0,8,18,.82);backdrop-filter:blur(9px)}
#resourceUpdateMask.show{display:flex}
#resourceUpdateWindow{width:min(560px,94vw);max-height:90vh;overflow:auto;padding:22px;border:1px solid rgba(39,213,226,.5);border-radius:14px;background:linear-gradient(145deg,#0b293b,#061724);box-shadow:0 0 34px rgba(0,190,210,.18);color:#d9faff}
#resourceUpdateWindow h3{margin:0;color:#e4fcff;font-size:18px}
#resourceUpdateWindow .resource-hint{margin:8px 0 18px;color:#85b8c4;font-size:11px;line-height:1.7}
#resourceUpdateWindow label{display:block;margin:12px 0 6px;color:#bde5eb;font-size:12px}
#resourceUpdateWindow input[type=text],#resourceUpdateWindow input[type=file]{width:100%;padding:10px;border:1px solid rgba(76,171,190,.4);border-radius:6px;background:#061522;color:#dffaff;font-size:12px}
#resourceUpdateWindow .resource-actions{display:flex;justify-content:flex-end;gap:9px;margin-top:18px}
#resourceUpdateWindow button{padding:9px 15px;border:1px solid rgba(57,196,209,.45);border-radius:6px;background:rgba(15,103,122,.35);color:#dffaff;cursor:pointer}
#resourceUpdateWindow button.primary{background:linear-gradient(90deg,#087eaa,#10aeb8);border:0}
#resourcePreviewMask{display:none;position:fixed;z-index:100001;inset:0;align-items:center;justify-content:center;padding:18px;background:rgba(0,8,18,.86);backdrop-filter:blur(9px)}
#resourcePreviewMask.show{display:flex}
#resourcePreviewWindow{width:min(760px,94vw);max-height:90vh;overflow:auto;padding:20px;border:1px solid rgba(39,213,226,.5);border-radius:14px;background:linear-gradient(145deg,#0b293b,#061724);color:#d9faff}
#resourcePreviewWindow header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:14px}
#resourcePreviewWindow header h3{margin:0;font-size:17px}
#resourcePreviewWindow header button{border:1px solid #287d8b;background:#0b3445;color:#dffaff;border-radius:6px;padding:7px 11px;cursor:pointer}
.resource-preview-sheet{min-height:340px;padding:28px;background:linear-gradient(180deg,#f7fbfc,#e8f1f4);color:#18323d;border-radius:8px;box-shadow:inset 0 0 0 1px #c7dce2}
.resource-preview-tag{font-size:10px;letter-spacing:1px;color:#16889a;font-weight:800}
.resource-preview-sheet h2{margin:24px 0 12px;color:#163d4a;font-size:24px}
.resource-preview-sheet p{font-size:13px;line-height:1.8;color:#55717b}
.resource-preview-line{height:2px;margin:22px 0;background:linear-gradient(90deg,#159eae,transparent)}
.resource-preview-info{white-space:pre-line;padding:14px;background:#fff;border:1px solid #d5e4e8;border-radius:6px;font-size:12px;line-height:2;color:#36515c}
.resource-preview-note{margin-top:18px;padding:16px;border:1px dashed #8bb9c3;border-radius:6px;text-align:center;color:#4d7a85;font-size:12px}
#teacherResourceList{margin-top:8px}
.teacher-resource-item{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:7px;padding:8px 9px;border:1px solid rgba(40,190,205,.25);background:rgba(3,35,48,.5);color:#bdebf0;font-size:10px}
.teacher-resource-item small{color:#6eb6c2;font-size:8px}
</style>

<style>
#studentIdSubmitMask{position:fixed;inset:0;z-index:14020;display:none;align-items:center;justify-content:center;padding:18px;background:rgba(1,9,18,.82);backdrop-filter:blur(9px)}
#studentIdSubmitMask.show{display:flex}
#studentIdSubmitWindow{width:min(440px,94vw);padding:24px;border:1px solid rgba(38,211,221,.55);border-radius:14px;background:linear-gradient(145deg,#0b2637,#061722);box-shadow:0 20px 70px #000a;color:#e8fbff}
#studentIdSubmitWindow h2{margin:0 0 8px;font-size:20px;color:#dffcff}
#studentIdSubmitWindow p{margin:5px 0 15px;color:#8fbac5;font-size:12px;line-height:1.7}
#studentIdSubmitWindow label{display:block;margin:12px 0 7px;color:#8dd6df;font-size:12px}
#studentIdInput{width:100%;padding:12px;border:1px solid rgba(39,194,208,.45);border-radius:7px;background:#061b29;color:#efffff;font-size:16px;outline:none}
#studentIdError{min-height:18px;margin-top:7px;color:#ff8790;font-size:11px}
.student-id-submit-actions{display:flex;justify-content:flex-end;gap:9px;margin-top:14px}
.student-id-submit-actions button{padding:9px 16px;border:1px solid #287d8c;border-radius:6px;background:#12394a;color:#dffcff;cursor:pointer}
.student-id-submit-actions button.primary{background:linear-gradient(135deg,#087e91,#0a596c);border-color:#28c7d2;font-weight:700}
</style>
</head>
<body>
<div id="dt-login-mask">
  <form id="dt-login-card" autocomplete="off">
    <p class="dt-login-kicker">CLASSROOM DIGITAL TWIN</p>
    <h1>课堂教学数字孪生平台</h1>
    <p class="dt-login-sub">智能制造实训教学管理系统</p>
    <label for="dt-login-user">登录账号</label>
    <input id="dt-login-user" name="username" type="text" placeholder="请输入教师或学生账号" autocomplete="username" required>
    <label for="dt-login-password">登录密码</label>
    <input id="dt-login-password" name="password" type="password" placeholder="请输入密码" autocomplete="current-password" required>
    <button id="dt-login-submit" type="submit">登 录 平 台</button>
    <p id="dt-login-error" role="alert"></p>
    <p id="dt-login-foot">教师与学生使用各自的账号登录</p>
  </form>
</div>

<div id="app">
<canvas id="scene"></canvas>
<div class="topbar">
  <div class="brand">课堂教学数字孪生平台<small>CLASSROOM DIGITAL TWIN · INTELLIGENT TRAINING CENTER</small></div>
  <div class="top-actions">
    <button class="top-btn" onclick="showPanel('overview')">实训总览</button>
    <button class="top-btn" onclick="showPanel('devices')">设备管理</button>
    <button class="top-btn" onclick="showPanel('data')">数据分析</button>
    <button class="top-btn" onclick="showPanel('camera')">视频监控</button>
    <button class="top-btn" onclick="openPersonnelPanel()">人员属性</button>
    <button class="top-btn student-top-btn" onclick="openStudentReport()">真实操作成绩总览</button>
    <button class="top-btn" onclick="resetCameraView()">视角复位</button>
    <div class="clock" id="clock"></div>
  </div>
</div>
<div class="corner">CLASSROOM 3D VISUALIZATION　/　智能制造实训教学空间</div>
<div class="legend">HPY-RS03 立式一体化实训控制台　·　3D DIGITAL TWIN</div>

<div class="panel left">
  <div class="panel-title">设备运行监控 <span>DEVICE MONITOR</span></div>
  <div class="panel-summary equipment-summary">
    <div><b id="deviceTotal">07</b><small>设备总数</small></div>
    <div><b class="summary-green" id="onlineCount">02</b><small>在线运行</small></div>
    <div><b class="summary-cyan" id="readyCount">04</b><small>正常待运行</small></div>
    <div><b class="summary-amber" id="inspectCount">01</b><small>待检查</small></div>
  </div>
  <div class="section-label equipment-toggle" id="equipmentToggle" role="button" tabindex="0" aria-expanded="false" onclick="toggleEquipmentList()">
    <span class="equipment-toggle-title">实训设备列表</span>
    <span class="section-note">EQUIPMENT STATUS</span>
    <span class="toggle-caret" id="equipmentCaret">⌄</span>
  </div>
  <div class="equipment-list" id="equipmentList" hidden>
    <div class="device running" data-device="1" onclick="selectDevice(this,1)"><span><i class="dot"></i>HPY-RS03 实训台 01</span><b class="status">运行中</b></div>
    <div class="device running" data-device="2" onclick="selectDevice(this,2)"><span><i class="dot"></i>HPY-RS03 实训台 02</span><b class="status">运行中</b></div>
    <div class="device ready" data-device="3" onclick="selectDevice(this,3)"><span><i class="dot ready"></i>HPY-RS03 实训台 03</span><b class="status ready">正常·待运行</b></div>
    <div class="device inspect" id="device04" data-device="4" onclick="selectDevice(this,4)"><span><i class="dot warn"></i>HPY-RS03 实训台 04</span><b class="status warn">待检查</b></div>
    <div class="device ready" data-device="5" onclick="selectDevice(this,5)"><span><i class="dot ready"></i>HPY-RS03 实训台 05</span><b class="status ready">正常·待运行</b></div>
    <div class="device ready" data-device="6" onclick="selectDevice(this,6)"><span><i class="dot ready"></i>HPY-RS03 实训台 06</span><b class="status ready">正常·待运行</b></div>
    <div class="device ready" data-device="7" onclick="selectDevice(this,7)"><span><i class="dot ready"></i>HPY-RS03 实训台 07</span><b class="status ready">正常·待运行</b></div>
  </div>
  <div class="section-label">设备实时参数</div>
  <div class="metric-grid">
    <div class="metric"><label>主轴转速</label><strong id="rpm">3200</strong><em>rpm</em></div>
    <div class="metric"><label>主轴负载</label><strong id="load">68</strong><em>%</em></div>
    <div class="metric"><label>设备温度</label><strong id="temp">36.5</strong><em>℃</em></div>
    <div class="metric"><label>运行时长</label><strong>08:26</strong><em>h</em></div>
  </div>
  <div class="section-label">实训运行状态</div>
  <div class="bar-row"><span>运行时间</span><div class="bar"><i style="width:86%"></i></div><b>86%</b></div>
  <div class="bar-row"><span>实训进度</span><div class="bar"><i style="width:72%"></i></div><b>72%</b></div>
  <div class="bar-row"><span>健康指数</span><div class="bar"><i style="width:96%"></i></div><b>96%</b></div>
  <div class="section-label">实训负荷趋势</div>
  <canvas id="loadChart" class="chart" width="420" height="150"></canvas>
  <div class="chart-labels"><span>08:00</span><span>10:00</span><span>12:00</span><span>14:00</span><span>16:00</span></div>
  <div class="section-label">教学资源 <button id="teacherResourceUpdateBtn" type="button" onclick="openResourceUpdate()" style="display:none">＋ 更新教学资源</button></div><div id="teacherResourceList"></div>
  <div class="video-demo-entry" onclick="openVideoDemo()">
    <div class="demo-left"><div class="demo-play">▶</div><div><b>视频操作演示</b><small>HPY-RS03 实训操作教学</small></div></div>
    <span style="color:#55dce2;font-size:17px">›</span>
  </div>
  <div class="video-demo-entry theory-entry" onclick="openTheoryExam()">
    <div class="demo-left"><div class="demo-play theory-play">✎</div><div><b>理论考试 · 真题练习</b><small>数控加工理论知识 · 五套独立试卷</small></div></div>
    <span style="color:#55dce2;font-size:17px">›</span>
  </div>
</div>

<div class="panel right">
  <div class="panel-title">实训数据分析 <span>DATA ANALYSIS</span></div>
  <div class="panel-summary right-summary">
    <div><b>96.8<span>%</span></b><small>平均实训效率</small></div>
    <div><b>56</b><small>今日实训人数</small></div>
    <div><b class="summary-amber">04</b><small>事件记录</small></div>
  </div>
  <div class="section-label">实训运行总览 <span class="section-note">LIVE OVERVIEW</span></div>
  <div class="ring-wrap"><div class="ring"><b>93.8%</b></div><div class="ring-info">设备综合运行率<br><strong>正常运行</strong><br>实训状态良好</div></div>
  <div class="section-label">关键实训指标</div>
  <div class="metric-grid">
    <div class="metric"><label>今日实训人数</label><strong id="output">56</strong><em>人</em></div>
    <div class="metric"><label>完成任务数</label><strong id="goodCount">86</strong><em>项</em></div>
    <div class="metric"><label>待完成任务</label><strong id="badCount">12</strong><em>项</em></div>
    <div class="metric"><label>任务完成率</label><strong id="yieldRate">87.8</strong><em>%</em></div>
  </div>
  <div class="section-label">各工位实训效率对比</div>
  <canvas id="effChart" class="chart" width="420" height="150"></canvas>
  <div class="section-label">视频监控窗口 <span style="margin-left:auto;color:#55b9c7">CAM-01 ONLINE</span></div>
  <div class="camera">
    <div class="cam-label">● LIVE / 实训室全景</div>
    <div class="cam-machine" style="left:7%"></div><div class="cam-machine" style="left:38%"></div><div class="cam-machine" style="left:69%"></div><div style="position:absolute;bottom:22px;left:27%;width:12px;height:37px;background:#203e4b;border-radius:7px 7px 2px 2px;box-shadow:0 -10px 0 -1px #c79d7a,0 0 0 1px #7ba5ae"></div><div style="position:absolute;bottom:22px;left:60%;width:12px;height:37px;background:#4a596a;border-radius:7px 7px 2px 2px;box-shadow:0 -10px 0 -1px #c79d7a,0 0 0 1px #7ba5ae"></div>
    <div class="cam-time" id="camTime">CAM-01　--:--:--</div>
  </div>
  <div class="section-label">告警预警列表</div>
  <div class="alert red">10:16:08　工位04 设备状态待确认</div>
  <div class="alert">10:12:08　工位04 急停状态待确认</div>
  <div class="alert ok">09:48:21　工位02 实训任务完成</div>
  <div class="alert ok">09:32:06　监控网络连接正常</div>
  <div class="section-label">自动对刀检测 <span class="section-note">TOOL SETTER</span></div>
  <div class="tool-card">
    <div class="tool-card-head">
      <div><span class="tool-live-dot" id="toolLiveDot"></span><b id="toolStateTitle">安全接近区间</b></div>
      <span class="tool-station-tag">STATION 01</span>
    </div>
    <div class="tool-signal-row">
      <div class="tool-signal active" id="signalGreen"><i></i><span>绿灯</span><small>安全接近</small></div>
      <div class="tool-signal" id="signalAmber"><i></i><span>橙灯</span><small>临近对刀点</small></div>
      <div class="tool-signal" id="signalRed"><i></i><span>红灯</span><small>触发记录</small></div>
    </div>
    <div class="tool-coordinate">
      <div><small>触发坐标 X / Y / Z</small><b id="toolCoord">等待触发信号</b></div>
      <div><small>刀长补偿记录</small><b id="toolOffset">--</b></div>
    </div>
    <div class="tool-event" id="toolEvent">刀尖正在接近对刀面，当前处于安全距离</div>
    <div class="tool-actions">
      <button class="tool-demo-btn" id="toolDemoEntryBtn" onclick="openToolDemoPage()">⚙ 数控加工</button>
      <button class="tool-beep-btn" id="toolBeepBtn" onclick="toggleToolBeep()">♫ 蜂鸣关闭</button>
    </div>
    <div class="tool-note">信号逻辑：绿＝设备正常；橙＝预警、待处理或正常测头触发待退刀；红＝超程、错位碰撞或设备故障，触发急停。X/Y 对准测头中心后，Z 轴按测头表面距离判断。模拟信号，非真实机床测量。</div>
  </div>
</div>

<div class="actionbar">
  <button class="action" id="alarmBtn" onclick="toggleAlarm()">⚠ 设备告警</button>
  <button class="action" id="patrolBtn" onclick="runPatrol()">✓ 一键巡检</button>
  <button class="action" onclick="resetCameraView()">◎ 视角复位</button>
  <button class="action student-report-open" onclick="openStudentReport()">▤ 成绩总览 / 详细报告</button>
  <button class="action teacher-only-action" id="studentConnectBtn" onclick="openStudentConnect()">⌁ 检测数据接入（教师）</button>
  <button class="action student-practical-entry" id="studentPracticalEntryBtn" style="display:none" onclick="startStudentPracticalTraining()">▶ 学生实操训练</button>
  <button class="action role-disabled" id="dispatchTaskBtn" aria-disabled="true" title="请教师登录后下发任务" onclick="dispatchTask()">⇧ 实训任务下发（教师）</button>
</div>
<div class="bottom">
 <div class="bottom-card"><label>当前实训任务</label><strong id="task">等待下发</strong><span class="spark">▰</span></div>
 <div class="bottom-card"><label>设备总数 / 在线设备</label><strong><span id="bottomDeviceTotal">07</span> / <span id="bottomOnlineCount">02</span></strong><small>台</small></div>
 <div class="bottom-card student-bottom-card"><label>真实检测学生</label><strong id="studentTotal">--</strong><small>人</small></div>
 <div class="bottom-card student-bottom-card"><label>已完成测试</label><strong id="studentCompleted">--</strong><small>人</small></div>
 <div class="bottom-card student-bottom-card"><label>平均成绩</label><strong id="studentAverage">--</strong><small>分</small></div>
 <div class="bottom-card student-bottom-card"><label>合格率</label><strong id="studentPassRate">--</strong><small>%</small></div>
 <div class="bottom-card"><label>系统运行状态</label><strong id="systemState">待启动</strong><small id="systemStateHint">等待实训任务下发</small></div>
</div>


<div class="tool-demo-mask" id="toolDemoModal" onclick="closeToolDemo(event)">
  <section class="tool-demo-window" onclick="event.stopPropagation()">
    <header class="tool-demo-header">
      <div><div class="tool-demo-kicker">CNC TOOL SETTER · LIVE SIMULATION</div><h2>自动对刀过程监控</h2><p>HPY-RS03 数控实训台 · 自动对刀单元</p></div>
      <button class="tool-demo-close" onclick="closeToolDemo()">✕</button>
    </header>
    <div class="tool-demo-launchbar">
      <span class="tool-demo-launch-label">选择演示模式</span>
      <button type="button" class="tool-launch-probe" id="startProbeDemoBtn" onclick="startToolSetterDemo()">▶ 启动对刀演示</button>
      <button type="button" class="tool-launch-cnc" id="startCncProcessBtn" onclick="startCncMachining(1)">⚙ 启动数控加工</button>
      
      <button type="button" class="tool-launch-cnc" id="startCncCenterTwoBtn" onclick="startCncMachining(2)">⚙ 启动数控中心二</button>
    </div>
    <div class="tool-demo-statusbar"><span class="tool-demo-live"></span><b id="demoStageTitle">准备就绪 · 等待启动</b><span class="tool-demo-step" id="demoStageStep">STAGE 01 / 04</span></div>
    <div class="tool-demo-main">
      <div class="tool-demo-visual">
        <div class="tool-machine-toolbar"><div class="tool-visual-label">三轴立式加工中心仿真视图 · 立式加工中心 / 自动对刀单元</div><div><button type="button" class="tool-guard-toggle" id="toolGuardToggle" onclick="toggleToolMachineGuard()">移除机床外防护罩</button><span class="tool-guard-state" id="toolGuardState">防护罩：已安装</span></div></div>
        <div class="tool-machine-scene tool3d-scene" id="toolMachineScene">
          <canvas id="tool3DCanvas" aria-label="可旋转的数控加工中心三维仿真"></canvas>
          <div class="tool3d-hud"><span><i class="hud-live"></i> CNC MACHINE · 3D LIVE</span><span id="demoMachineState">READY</span></div>
          <div class="tool3d-axis-readout"><div class="axis-readout-title">三轴实时位置 · MACHINE COORD</div><div class="axis-value axis-x"><i>X</i><span>左右 / 左右导轨</span><b id="demoReadoutX">0.000</b><em>mm</em></div><div class="axis-value axis-y"><i>Y</i><span>前后 / 纵向工作台</span><b id="demoReadoutY">0.000</b><em>mm</em></div><div class="axis-value axis-z"><i>Z</i><span>上下 / 主轴滑枕</span><b id="demoReadoutZ">8.000</b><em>mm</em></div><div class="axis-rpm">主轴转速 <b id="demoReadoutRPM">0</b> rpm</div></div>
          <div class="tool3d-axis-legend"><span><i class="axis-dot axis-x-dot"></i><b>X</b> 左右移动</span><span><i class="axis-dot axis-y-dot"></i><b>Y</b> 前后移动</span><span><i class="axis-dot axis-z-dot"></i><b>Z</b> 上下移动</span></div>
          <div class="tool3d-help">鼠标拖动旋转 · 滚轮缩放 · 右键平移</div>
          <div class="tool3d-crosshair">＋</div>
        </div>
      </div>
      <div class="tool-demo-side">
        <div class="tool-demo-label">三色信号灯状态</div>
        <div class="tool-demo-lamps">
          <div class="demo-lamp green active" id="demoLampGreen"><i></i><span>绿灯</span><small>正常运行</small></div>
          <div class="demo-lamp amber" id="demoLampAmber"><i></i><span>橙灯</span><small>预警 / 待处理</small></div>
          <div class="demo-lamp red" id="demoLampRed"><i></i><span>红灯</span><small>故障 / 急停</small></div>
        </div>
        <div class="tool-demo-data-panel">
          <div class="tool-demo-label">实时坐标 / 触发数据 <span style="float:right;color:#5caeb9;font-size:9px">LIVE DATA</span></div>
          <div class="demo-coordinate-grid">
            <div><small>X 坐标</small><b id="demoCoordX">--.---</b><em>mm</em></div>
            <div><small>Y 坐标</small><b id="demoCoordY">--.---</b><em>mm</em></div>
            <div><small>Z 坐标</small><b id="demoCoordZ">等待触发</b><em>mm</em></div>
          </div>
          <div class="demo-offset-card"><small>刀长补偿计算</small><strong id="demoOffset">等待红灯触发</strong><span id="demoOffsetHint">触发后自动锁存坐标并计算</span></div>
        </div>
        <div class="tool-return-panel">
          <div class="tool-return-head"><span>当前安全距离</span><b id="demoReturnState">安全接近 · 8.00 mm</b></div>
          <div class="tool-return-track"><i id="demoDistanceBar"></i></div>
          <div class="tool-return-message" id="demoReturnMessage">Z 轴保持在安全高度，等待自动对刀流程启动。</div>
        </div>
        <div class="tool-demo-caption" id="demoStageMessage">刀尖位于安全接近区间，尚未接触对刀面。</div>
        <div class="tool-cnc-progress" id="cncProgressPanel" hidden><div class="tool-cnc-progress-head"><span id="cncProcessTitle">数控加工准备</span><b id="cncPercent">0%</b></div><div class="tool-cnc-track"><i id="cncProgressBar"></i></div><div class="tool-cnc-detail" id="cncProcessDetail">等待启动加工循环。</div></div>
        <div class="tool-demo-timeline tool-demo-side-timeline">
          <div class="demo-stage active" id="demoStep1"><i>01</i><span>安全接近</span></div>
          <div class="demo-stage" id="demoStep2"><i>02</i><span>临近提醒</span></div>
          <div class="demo-stage" id="demoStep3"><i>03</i><span>触发采样</span></div>
          <div class="demo-stage" id="demoStep4"><i>04</i><span>结果确认</span></div>
        </div>
      </div>
    </div>
    <div class="demo-manual tool-demo-controls">
      <div class="tool-control-group"><label>自动循环控制</label><button class="demo-jog primary" id="demoPauseBtn" onclick="pauseToolSetterDemo()">Ⅱ 暂停</button><button class="demo-jog" onclick="resetToolSetterDemo()">↺ 复位</button></div>
      <div class="tool-control-group axis-jog-group"><label>手动点动 X 轴 · 工作台左右</label><button class="demo-jog" onclick="jogToolAxis('x',-1)">X − 1.0</button><button class="demo-jog" onclick="jogToolAxis('x',-.1)">X − 0.1</button><button class="demo-jog" onclick="jogToolAxis('x',.1)">X + 0.1</button><button class="demo-jog" onclick="jogToolAxis('x',1)">X + 1.0</button></div>
<div class="tool-control-group axis-jog-group"><label>手动点动 Y 轴 · 工作台前后</label><button class="demo-jog" onclick="jogToolAxis('y',-1)">Y − 1.0</button><button class="demo-jog" onclick="jogToolAxis('y',-.1)">Y − 0.1</button><button class="demo-jog" onclick="jogToolAxis('y',.1)">Y + 0.1</button><button class="demo-jog" onclick="jogToolAxis('y',1)">Y + 1.0</button></div>
<div class="tool-control-group axis-jog-group"><label>手动点动 Z 轴 · 主轴上下</label><button class="demo-jog" onclick="jogToolAxis('z',-1)">Z − 1.0</button><button class="demo-jog" onclick="jogToolAxis('z',-.1)">Z − 0.1</button><button class="demo-jog" onclick="jogToolAxis('z',.1)">Z + 0.1</button><button class="demo-jog" onclick="jogToolAxis('z',1)">Z + 1.0</button></div>
      <div class="tool-control-group tool-feed-group"><label for="demoFeedRate">进给倍率 <b id="demoFeedValue">60%</b></label><input id="demoFeedRate" type="range" min="10" max="100" value="60" oninput="setDemoFeed(this.value)"><div class="tool-feed-scale"><span>慢速 10%</span><span>快速 100%</span></div></div>
    </div>
    <div class="tool-demo-footer"><div class="tool-demo-footnote" id="demoFooterNote">演示数据为模拟值，用于展示对刀流程。</div><button class="tool-demo-restart" id="demoRestartBtn" onclick="resetActiveToolSimulation()">↺ 复位当前演示</button></div>
    <div class="tool-demo-report" id="demoReport" hidden><b>✓ 测头检测完成</b><span>XYZ 触发坐标已锁存 · 需设置基准刀长后计算刀长补偿</span></div>
  </section>
</div>

<div class="video-modal-mask" id="videoModal" onclick="closeVideoDemo(event)">
  <div class="video-modal" onclick="event.stopPropagation()">
    <div class="video-modal-head">
      <div><div class="video-modal-title">▶ 视频操作演示</div><div class="video-modal-sub">HPY-RS03 立式一体化实训控制台 · 操作教学</div></div>
      <button class="video-close" onclick="closeVideoDemo()">✕</button>
    </div>
    <div class="video-stage">
      <video id="operationVideo" controls playsinline preload="metadata" style="display:none">
        <source id="operationVideoSource" src="__VIDEO_DATA_URL__" type="video/mp4">
        您的浏览器不支持 HTML5 视频播放。
      </video>
      <div class="video-empty" id="videoEmpty">
        <b>暂未添加操作演示视频</b>
        请将 MP4 视频命名为 <code>操作演示.mp4</code>，放在本程序 <code>.py</code> 文件同一目录后重新运行。
      </div>
    </div>
    <div class="video-hint">支持播放、暂停、进度拖动、音量调节和全屏。关闭播放器后将返回数字孪生主界面。</div>
  </div>
</div>


<div class="theory-modal-mask" id="theoryExamMask" onclick="closeTheoryExam(event)">
  <section class="theory-modal" onclick="event.stopPropagation()">
    <header class="theory-head">
      <div><div class="theory-title">理论考试 · 多套试卷练习</div><div class="theory-sub">5 套不同试卷可选 · 单项选择题 · 自动判分与逐题解析</div></div>
      <button class="theory-close" onclick="closeTheoryExam()">✕</button>
    </header>
    <div class="theory-meta"><span>考试模式：分套练习</span><span>题目数量：10 题</span><span>每题 10 分</span><span>满分：100 分</span></div>
    <div class="theory-progress"><i id="theoryProgressBar"></i></div>
    <div id="theoryQuestionList"></div>
    <div class="theory-actions">
      <span id="theoryAnsweredCount" style="font-size:10px;color:#81b8c8">已答 0 / 10 题</span>
      <div style="display:flex;gap:8px"><button onclick="renderTheorySelection()">返回选卷</button><button onclick="resetTheoryExam()">重新作答</button><button class="primary" id="theorySubmitBtn" onclick="submitTheoryExam()">提交试卷</button></div>
    </div>
    <div class="theory-result" id="theoryExamResult"></div>
  </section>
</div>


<div class="student-report-mask" id="studentReportMask" onclick="closeStudentReport(event)">
  <section class="student-report-window" onclick="event.stopPropagation()">
    <header class="student-report-head">
      <div><h2>学生真实操作检测报告</h2><p id="studentReportSubtitle">等待教师下发实训任务 · 仅展示接入的真实设备操作记录</p></div>
      <button class="student-report-close" onclick="closeStudentReport()">✕</button>
    </header>
    <div class="student-report-content" id="studentReportContent"></div>
  </section>
</div>
<div class="student-connect-mask" id="studentConnectMask" onclick="closeStudentConnect(event)">
  <section class="student-connect-window" onclick="event.stopPropagation()">
    <header class="student-connect-head">
      <div><h2>真实操作数据接入</h2><p>连接实训设备网关 / 教学平台 WebSocket 数据流</p></div>
      <button class="student-report-close" onclick="closeStudentConnect()">✕</button>
    </header>
    <div class="student-connect-body">
      <label for="studentWsUrl">设备数据网关 WebSocket 地址</label>
      <input id="studentWsUrl" type="url" placeholder="例如：wss://你的设备网关/ws/student-operations" autocomplete="off">
      <div class="student-connect-help">
        <b>真实操作数据格式（每完成一个实操环节，由设备网关推送一条 JSON；学生完成整套实操后再输入学号）：</b><br>
        {"device_id":"01","operation":"safety_check","status":"pass","detail":"急停与安全互锁检查通过","timestamp":"2026-12-20T10:30:00+08:00","task_id":"0827"}<br>
        <b>operation 可用值：</b> safety_check（安全检查）、clamping（工件装夹）、tool_setting（对刀操作）、program_setup（程序设置）、machining_check（加工检查）。<br>
        <b>评分规则：</b>安全检查、工件装夹、对刀操作、程序设置、加工检查共 5 个实操环节，每项 20 分，按设备上报的通过/未通过结果计分。新流程事件必须包含 device_id、operation、status；同一任务和设备的五项实操记录齐全后，学生再输入学号提交。也兼容设备直接上报 student_id 的旧格式。必须连接真实设备控制器、PLC/边缘网关或教学平台；未收到真实操作记录时不生成成绩，不使用模拟数据。建议使用 HTTPS 页面对应的 wss:// 地址。
      </div>
      <div class="student-feed-status" id="studentFeedStatus"><i></i><span>尚未连接真实操作数据源</span></div>
      <div class="student-connect-actions">
        <button onclick="disconnectStudentFeed()">断开连接</button>
        <button class="primary" onclick="connectStudentFeed()">连接数据源</button>
      </div>
    </div>
  </section>
</div>


<div id="studentIdSubmitMask" onclick="if(event.target===this)closeStudentIdSubmit()">
 <section id="studentIdSubmitWindow" onclick="event.stopPropagation()">
  <h2>实操完成 · 提交学号</h2>
  <p>设备已上报本次实操的完整操作记录。请输入你的学号，将本次真实实操过程绑定到个人成绩。</p>
  <p>实训任务：<b id="studentIdTask">--</b>　设备：<b id="studentIdDevice">--</b></p>
  <label for="studentIdInput">学生学号</label>
  <input id="studentIdInput" type="text" maxlength="32" autocomplete="off" placeholder="请输入本人学号" onkeydown="if(event.key==='Enter')submitPracticalStudentId()">
  <div id="studentIdError"></div>
  <div class="student-id-submit-actions"><button type="button" onclick="closeStudentIdSubmit()">稍后提交</button><button type="button" class="primary" onclick="submitPracticalStudentId()">确认提交并评分</button></div>
 </section>
</div>

<div id="resourceUpdateMask" onclick="closeResourceUpdate(event)">
<section id="resourceUpdateWindow" onclick="event.stopPropagation()">
<h3>更新教学资源</h3>
<p class="resource-hint">模拟模式：从电脑选择文件后，平台只保存资源名称和文件信息，生成模拟预览；不会上传或保存文件正文。</p>
<label for="resourceDisplayName">资源名称</label>
<input id="resourceDisplayName" type="text" placeholder="例如：数控加工操作指导书">
<label for="resourceDemoFile">选择文件（PDF、Word、PPT、图片、视频等）</label>
<input id="resourceDemoFile" type="file" accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.jpg,.jpeg,.png,.mp4,.mov,.avi">
<div class="resource-actions">
<button type="button" onclick="closeResourceUpdate()">取消</button>
<button class="primary" type="button" onclick="submitResourceUpdate()">发布资源</button>
</div></section></div>
<div id="resourcePreviewMask" onclick="closeResourcePreview(event)">
<section id="resourcePreviewWindow" onclick="event.stopPropagation()">
<header><h3 id="resourcePreviewTitle">教学资源预览</h3><button type="button" onclick="closeResourcePreview()">关闭预览</button></header>
<div id="resourcePreviewBody"></div>
</section></div>
<div class="modal-mask" id="modalMask" onclick="closePanel(event)"><div class="modal" onclick="event.stopPropagation()"><div class="modal-head"><b id="modalTitle">模块详情</b><button class="close-btn" onclick="closePanel()">✕</button></div><div id="modalBody" class="modal-body"></div></div></div>
<div class="toast" id="toast"></div>
</div>

<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"}}
</script>
<script type="module">
import * as THREE from 'three';
import {OrbitControls} from 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js';

const canvas=document.getElementById('scene');
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
renderer.setSize(innerWidth,innerHeight);
renderer.shadowMap.enabled=true;
renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.32;

const scene=new THREE.Scene();
scene.background=new THREE.Color(0x061724);
scene.fog=new THREE.Fog(0x061724,42,105);
const camera=new THREE.PerspectiveCamera(39,innerWidth/innerHeight,.1,150);
camera.position.set(16.2,9.1,21.8);
const controls=new OrbitControls(camera,renderer.domElement);
controls.target.set(0,1.95,-0.5);
controls.enableDamping=true;controls.dampingFactor=.055;
controls.minDistance=12;controls.maxDistance=39;
controls.maxPolarAngle=Math.PI*.46;
controls.minPolarAngle=.18;
controls.update();
const defaultPos=new THREE.Vector3(16.2,9.1,21.8);
const defaultTarget=new THREE.Vector3(0,1.95,-0.5);
window.setToolTowerState=(index,state)=>{
 const tower=toolTowerLights[index];if(!tower)return;
 const active={green:state==='green',amber:state==='amber',red:state==='red'};
 Object.entries(tower).forEach(([name,lens])=>{
   lens.material.emissiveIntensity=active[name]?1.15:.055;
   lens.material.color.setHex(name==='green'?0x24e6a5:name==='amber'?0xffbf4b:0xf0444e);
 });
};

scene.add(new THREE.HemisphereLight(0xc8f3ff,0x253b45,2.45));
const key=new THREE.DirectionalLight(0xf1fbff,3.25);key.position.set(-12,24,15);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-24;key.shadow.camera.right=24;key.shadow.camera.top=24;key.shadow.camera.bottom=-24;scene.add(key);
const cyanLight=new THREE.PointLight(0x00d9e8,52,46);cyanLight.position.set(-9,6,0);scene.add(cyanLight);
const blueLight=new THREE.PointLight(0x168cff,34,40);blueLight.position.set(10,5,-8);scene.add(blueLight);

const mat=(color,metalness=.25,roughness=.55,emissive=0x000000)=>new THREE.MeshStandardMaterial({color,metalness,roughness,emissive});
const floorMat=mat(0x687d83,.12,.78);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(34,25),floorMat);floor.rotation.x=-Math.PI/2;floor.position.y=-.08;floor.receiveShadow=true;scene.add(floor);
const grid=new THREE.GridHelper(34,34,0x64818a,0x354f59);grid.position.y=-.055;scene.add(grid);
const safety=mat(0xe3c34b,.12,.8);
function box(parent,x,y,z,w,h,d,material,cast=true,receive=true){const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),material);m.position.set(x,y,z);m.castShadow=cast;m.receiveShadow=receive;parent.add(m);return m;}
function cylinder(parent,x,y,z,r1,r2,h,material,segments=24){const m=new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,segments),material);m.position.set(x,y,z);m.castShadow=true;parent.add(m);return m;}
function line(parent,a,b,color=0x4b8290,r=.025){const d=new THREE.Vector3(...b).sub(new THREE.Vector3(...a));const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),8),new THREE.MeshBasicMaterial({color}));m.position.copy(new THREE.Vector3(...a).add(new THREE.Vector3(...b)).multiplyScalar(.5));m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());parent.add(m);return m;}

// Room shell: walls, windows, door, ceiling beams and industrial lighting
const wall=mat(0x234958,.24,.62), trim=mat(0x9ab7bf,.62,.38), glass=new THREE.MeshPhysicalMaterial({color:0x28718a,metalness:.28,roughness:.12,transparent:true,opacity:.72});
box(scene,0,3.35,-10.7,34,6.8,.28,wall);
box(scene,-16.85,3.35,0,.28,6.8,21.6,wall);
box(scene,16.85,3.35,0,.28,6.8,21.6,wall);
// Back wall window row
for(const x of [-11,-5,1,7]){
 box(scene,x,4.15,-10.52,4.7,2.15,.08,glass,false);
 box(scene,x,5.24,-10.44,4.85,.10,.12,trim);
 box(scene,x,3.06,-10.44,4.85,.10,.12,trim);
 box(scene,x,4.15,-10.43,.10,2.25,.12,trim);
}
// Teaching display wall: large interactive board, side rails and status strip
box(scene,-1.8,2.55,-10.43,7.4,2.45,.16,mat(0x0b202c,.45,.25),false);
box(scene,-1.8,2.55,-10.32,7.08,2.12,.035,mat(0x102f40,.25,.2,0x062b3a),false);
for(let i=0;i<7;i++)box(scene,-4.7+i*.88,3.18,-10.285,.62,.035,.018,mat(0x21c6d5,.1,.25,0x087e92),false);
for(let i=0;i<4;i++)box(scene,-4.65,2.72-i*.28,-10.285,2.1-i*.25,.025,.018,mat(0x5b9eaa,.1,.35,0x092b38),false);
box(scene,-1.8,1.28,-10.31,7.5,.08,.10,trim,false);
// right rear entry door
box(scene,14.9,1.55,-10.48,2.2,3.05,.12,mat(0x234b5b),false);
box(scene,14.25,1.55,-10.38,.08,2.6,.08,trim,false);
cylinder(scene,15.55,1.5,-10.25,.055,.055,.12,mat(0xd8c77b));
// ceiling rafters and roof ribs
for(const z of [-9,-5,-1,3,7,10])box(scene,0,6.45,z,34,.18,.18,trim,false);
for(const x of [-16,-11,-6,-1,4,9,14])box(scene,x,6.42,0,.16,.16,21,trim,false);
// ventilation ducts
box(scene,-12,5.95,-1,1.0,.62,18,mat(0x526f79,.65,.5));
for(const z of [-7,-2,3,8]){box(scene,-12,5.55,z,.52,.62,.52,trim);}
// LED fixtures
for(const x of [-10,-3,4,11])for(const z of [-6,2,8]){
 box(scene,x,6.13,z,3.2,.13,.48,mat(0xd7f6fa,.18,.22,0x2c7788),false);
 const lamp=new THREE.PointLight(0xb8f5ff,7.5,10);lamp.position.set(x,5.85,z);scene.add(lamp);
}
// Yellow walkway and station outlines
for(const x of [-14,14])box(scene,x,.015,0,.10,.025,19,safety,false);
box(scene,0,.018,9,27,.025,.10,safety,false);
box(scene,0,.018,-8.9,27,.025,.10,safety,false);
for(const x of [-11,-6,-1,4,9])box(scene,x,.02,0,.045,.025,16,safety,false);
// Individual machine work bays, aisle arrows and floor reflectors
for(const x of [-9,-3,3,9]){
 box(scene,x,.028,-4.8,3.25,.028,2.45,mat(0x78969b,.1,.8),false);
 box(scene,x,.035,-6.05,2.7,.025,.045,safety,false);
 box(scene,x,.035,-3.55,2.7,.025,.045,safety,false);
}
for(const z of [6.5,7.2])box(scene,0,.028,z,25,.025,.035,safety,false);

// Console materials and equipment groups
const cabinet=mat(0xa9bec3,.66,.31), cabinetDark=mat(0x344f5b,.72,.30), black=mat(0x101d26,.52,.32), screenMat=new THREE.MeshStandardMaterial({color:0x061a27,emissive:0x079bb7,emissiveIntensity:.82,metalness:.25,roughness:.16}), keyMat=mat(0xd5e4e6,.42,.26), red=mat(0xf0444e,.18,.24,0x79151c), green=mat(0x24e6a5,.12,.2,0x08754d), amber=mat(0xffbf4b,.12,.22,0x7b4a0a);
const stations=[];
const toolTowerLights={};
function makeConsole(x,z,index){
 const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);
 // HPY-RS03: white one-piece mobile training console, based on the supplied reference photos
 const white=new THREE.MeshStandardMaterial({color:0xe8e9e6,metalness:.16,roughness:.34});
 const whiteSide=new THREE.MeshStandardMaterial({color:0xd8dcda,metalness:.20,roughness:.42});
 const blackGlass=new THREE.MeshPhysicalMaterial({color:0x07131b,metalness:.42,roughness:.12,clearcoat:.9,clearcoatRoughness:.08});
 const darkPanel=new THREE.MeshStandardMaterial({color:0x171e23,metalness:.38,roughness:.34});
 const silver=new THREE.MeshStandardMaterial({color:0x9da8aa,metalness:.78,roughness:.25});
 const rubber=new THREE.MeshStandardMaterial({color:0x171b1e,metalness:.12,roughness:.72});
 const redButton=new THREE.MeshStandardMaterial({color:0xe51d25,metalness:.12,roughness:.28,emissive:0x370000});
 const greenLed=new THREE.MeshStandardMaterial({color:0x26e5a5,emissive:0x087a54,emissiveIntensity:.8});
 const amberLed=new THREE.MeshStandardMaterial({color:0xffc34b,emissive:0x754000,emissiveIntensity:.7});
 const blueLed=new THREE.MeshStandardMaterial({color:0x2ac6ef,emissive:0x075b88,emissiveIntensity:.8});
 // Low, wide wheeled base and broad white cabinet body
 box(g,0,.12,0,2.55,.20,1.72,rubber);
 for(const xx of [-1.02,1.02])for(const zz of [-.62,.62]){
   const caster=cylinder(g,xx,.10,zz,.105,.105,.10,silver,18);caster.rotation.x=Math.PI/2;
   cylinder(g,xx,.055,zz,.055,.055,.08,rubber,16);
 }
 box(g,0,.94,-.02,2.35,1.58,1.48,white);
 // front lower access panel, seams and vent grille
 box(g,0,.91,.735,2.12,1.38,.035,whiteSide,false);
 box(g,.52,.91,.765,.72,.74,.025,white,false);
 for(let i=0;i<9;i++)box(g,.20+i*.075,.52,.789,.045,.018,.012,silver,false);
 box(g,-.78,1.48,.765,.06,.23,.035,silver,false);
 // upper sloped monitor housing: angled rear spine with large framed widescreen
 const back=box(g,0,2.30,-.28,2.18,1.54,.18,white);back.rotation.x=-.17;
 // screen frame tilted slightly backward
 const frame=box(g,0,2.52,.00,2.02,1.25,.16,blackGlass);frame.rotation.x=-.12;
 const screen=box(g,0,2.53,.092,1.78,1.00,.025,new THREE.MeshStandardMaterial({color:0x102b36,emissive:0x063344,emissiveIntensity:.48,metalness:.22,roughness:.18}));screen.rotation.x=-.12;
 // screen content lines and status blocks
 for(let i=0;i<5;i++)box(g,-.70+i*.30,2.91,.113,.22,.025,.008,mat(0x4ac5d4,.05,.3,0x0a4b5b),false);
 for(let i=0;i<4;i++)box(g,-.69,2.73-i*.13,.115,.42-i*.035,.018,.008,mat(0x73aeb8,.05,.4,0x092e3a),false);
 box(g,.48,2.70,.116,.42,.38,.012,mat(0x123f50,.1,.25,0x07556b),false);
 // HPY-RS03 model name strip above screen
 box(g,0,3.18,-.005,1.92,.19,.10,whiteSide,false);
 // desk / operator shelf projecting forward
 box(g,0,1.72,.86,2.78,.18,1.02,white);
 box(g,0,1.615,.91,2.70,.055,.94,mat(0x262b2e,.28,.5),false);
 // angled black control deck, with dense real-world button layout
 const deck=box(g,0,1.91,.93,1.78,.10,.68,darkPanel);deck.rotation.x=-.16;
 // panel border
 box(g,0,1.975,.93,1.82,.025,.72,silver,false).rotation.x=-.16;
 // rows of illuminated and physical keys
 for(let r=0;r<3;r++)for(let c=0;c<7;c++){
   const bx=-.68+c*.225, by=1.93-r*.105;
   const color=(r===2&&c===1)?redButton:((r===0&&c===5)?amberLed:((c===0&&r===1)?greenLed:keyMat));
   box(g,bx,by,1.245,.115,.055,.065,color,false);
   box(g,bx,by+.035,1.282,.09,.012,.012,black,false);
 }
 // rotary selectors and knobs (cylinders face forward)
 for(const [kx,ky,rr] of [[-.64,2.09,.095],[-.28,2.09,.105],[.12,2.09,.085],[.48,2.09,.085],[.72,2.09,.075]]){
   const collar=cylinder(g,kx,ky,1.20,rr*1.28,rr*1.28,.07,silver,24);collar.rotation.x=Math.PI/2;
   const knob=cylinder(g,kx,ky,1.25,rr,rr,.10,black,24);knob.rotation.x=Math.PI/2;
   box(g,kx,ky+rr*.55,1.31,.018,rr*.48,.018,white,false);
 }
 // large emergency stop with yellow safety collar
 const collar=cylinder(g,-.70,1.79,1.22,.19,.19,.09,amberLed,32);collar.rotation.x=Math.PI/2;
 const eStop=cylinder(g,-.70,1.79,1.30,.135,.135,.12,redButton,32);eStop.rotation.x=Math.PI/2;
 // separate manual pulse handwheel mounted on right side of control deck
 const wheel=new THREE.Mesh(new THREE.TorusGeometry(.19,.027,12,36),silver);wheel.position.set(1.05,1.91,1.13);wheel.rotation.x=Math.PI/2;g.add(wheel);
 const hub=cylinder(g,1.05,1.91,1.16,.065,.065,.10,black,24);hub.rotation.x=Math.PI/2;
 const spoke1=box(g,1.05,1.91,1.19,.025,.32,.025,silver,false);const spoke2=box(g,1.05,1.91,1.19,.32,.025,.025,silver,false);
 // keyboard on the work shelf, separate keycaps and space bar
 box(g,-.40,1.69,1.24,1.16,.055,.40,rubber,false);
 for(let r=0;r<4;r++)for(let c=0;c<13;c++)box(g,-.91+c*.085,1.73-r*.025,1.39-r*.085,.064,.018,.055,mat(0x9ca8aa,.12,.45),false);
 box(g,-.42,1.655,1.13,.38,.025,.07,mat(0xb8c0c0,.12,.55),false);
 // side-mounted coiled cable and protective conduit, routed down cabinet
 const cableCurve=new THREE.CatmullRomCurve3([new THREE.Vector3(1.12,2.95,-.30),new THREE.Vector3(1.28,2.72,-.12),new THREE.Vector3(1.28,2.15,.15),new THREE.Vector3(1.30,1.25,.34),new THREE.Vector3(1.28,.35,.48)]);
 const cable=new THREE.Mesh(new THREE.TubeGeometry(cableCurve,42,.035,8,false),rubber);g.add(cable);
 // industrial three-colour stack light: green bottom, amber middle, red top
 cylinder(g,-.86,3.34,-.34,.052,.052,.24,silver,18);
 cylinder(g,-.86,3.57,-.34,.115,.115,.52,black,24);
 const towerGreen=cylinder(g,-.86,3.43,-.34,.086,.086,.115,greenLed,24);
 const towerAmber=cylinder(g,-.86,3.57,-.34,.086,.086,.115,amberLed,24);
 const towerRed=cylinder(g,-.86,3.71,-.34,.086,.086,.115,redButton,24);
 for(const lens of [towerGreen,towerAmber,towerRed]){lens.material= lens.material.clone();lens.material.emissiveIntensity=.08;}
 towerGreen.material.emissiveIntensity=.95;
 toolTowerLights[index]={green:towerGreen,amber:towerAmber,red:towerRed};
 // ventilation slots, tiny screws and feet detail
 for(let i=0;i<8;i++)box(g,.48+i*.09,.40,.777,.055,.018,.012,black,false);
 for(const xx of [-.95,.95])for(const yy of [.30,1.55]){const screw=cylinder(g,xx,yy,.79,.025,.025,.018,silver,12);screw.rotation.x=Math.PI/2;}
 // small manufacturer badge on cabinet front
 box(g,0,1.12,.795,.72,.20,.025,white,false);
 box(g,0,1.13,.815,.58,.09,.012,mat(0x174a7a,.2,.3),false);
 // subtle side service panel
 box(g,1.185,1.02,-.12,.035,.68,.68,whiteSide,false);
 for(let i=0;i<6;i++)box(g,1.21,.78+i*.085,-.12,.018,.025,.44,silver,false);
 stations.push(g);return g;
}
// 7 machines arranged in two orderly rows, leaving central aisle
const pos=[[-9,-4.8],[-3,-4.8],[3,-4.8],[9,-4.8],[-6,3.0],[0,3.0],[6,3.0]];
pos.forEach((p,i)=>makeConsole(p[0],p[1],i+1));

// Student work tables, chairs and instructor desk
function makeDesk(x,z){
 const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);
 box(g,0,1.02,0,2.0,.14,1.1,mat(0x5d8490,.5,.48));
 for(const xx of [-.82,.82])for(const zz of [-.38,.38])box(g,xx,.50,zz,.10,1.0,.10,black);
 box(g,0,1.48,-.32,.82,.62,.10,black);box(g,0,1.48,-.255,.72,.48,.025,screenMat,false);
 box(g,0,1.10,.22,.70,.035,.34,mat(0x273d48),false);
}
function makeChair(x,z){
 const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);
 box(g,0,.58,0,.58,.14,.58,mat(0x315b6b));
 box(g,0,.96,-.24,.58,.68,.13,mat(0x416f7e));
 for(const xx of [-.22,.22])for(const zz of [-.22,.22])box(g,xx,.29,zz,.055,.55,.055,trim);
}
makeDesk(-12,1);makeDesk(12,1);makeDesk(-12,-4);makeDesk(12,-4);
[[-12,2.2],[-10.3,2.2],[10.3,2.2],[12,2.2],[-12,-2.3],[12,-2.3],[-12,-5.5],[12,-5.5]].forEach(p=>makeChair(...p));
// student terminal keyboards, desktop lamps and stools
for(const [x,z] of [[-12,1],[12,1],[-12,-4],[12,-4]]){
 box(scene,x,1.12,z+.23,.72,.045,.28,mat(0x172d38,.45,.35),false);
 for(let k=0;k<5;k++)box(scene,x-.27+k*.135,1.15,z+.23,.09,.018,.13,mat(0x6d8990,.35,.4),false);
 cylinder(scene,x+.72,1.28,z-.25,.055,.055,.34,trim,12);
 const glow=new THREE.PointLight(0x39cfe0,1.2,2);glow.position.set(x+.72,1.55,z-.25);scene.add(glow);
}
// teacher podium
box(scene,-13,.72,7,2.6,1.4,1.5,mat(0x3d6675));box(scene,-13,1.65,6.6,1.0,.65,.12,black);box(scene,-13,1.65,6.53,.88,.52,.025,screenMat,false);
// CCTV cameras with bracket and lens
function makeCCTV(x,z,rot=0){
 const g=new THREE.Group();g.position.set(x,5.4,z);g.rotation.y=rot;scene.add(g);
 box(g,0,.15,0,.48,.16,.42,trim);line(g,[0,.1,0],[0,-.08,.38],0x8bb6c0,.035);
 box(g,0,-.16,.55,.42,.26,.52,black);cylinder(g,0,-.16,.83,.12,.12,.10,mat(0x8fbcc7),20);
 const lens=new THREE.Mesh(new THREE.CircleGeometry(.085,20),new THREE.MeshBasicMaterial({color:0x15ddec}));lens.position.set(0,-.16,.89);g.add(lens);
}
makeCCTV(-15,-9,.6);makeCCTV(15,-9,2.5);makeCCTV(-15,9,-.6);makeCCTV(15,9,-2.5);

// Human silhouettes for classroom scale
function limbBetween(parent,a,b,radius,material){
 const A=new THREE.Vector3(...a),B=new THREE.Vector3(...b),d=B.clone().sub(A);
 const mesh=new THREE.Mesh(new THREE.CylinderGeometry(radius*.82,radius,d.length(),12),material);
 mesh.position.copy(A.add(B).multiplyScalar(.5));mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());mesh.castShadow=true;parent.add(mesh);
 const joint=new THREE.Mesh(new THREE.SphereGeometry(radius*1.02,12,10),material);joint.position.set(...b);joint.castShadow=true;parent.add(joint);return mesh;
}
function makePerson(x,z,shirt=0x286b87,pose='standing'){
 const g=new THREE.Group();g.position.set(x,0,z);scene.add(g);
 const skin=new THREE.MeshStandardMaterial({color:0xc99573,roughness:.78});
 const top=new THREE.MeshStandardMaterial({color:shirt,roughness:.72});
 const pants=new THREE.MeshStandardMaterial({color:0x263744,roughness:.82});
 const shoe=new THREE.MeshStandardMaterial({color:0x151e24,roughness:.8});
 const hair=new THREE.MeshStandardMaterial({color:0x20252a,roughness:.9});
 // human proportions, layered torso, neck, head and face
 const torso=new THREE.Mesh(new THREE.CapsuleGeometry(.235,.48,7,14),top);torso.position.set(0,1.16,0);torso.castShadow=true;g.add(torso);
 const collar=new THREE.Mesh(new THREE.TorusGeometry(.105,.025,8,18),mat(0xd6dfe0,.05,.75));collar.position.set(0,1.40,.02);collar.rotation.x=Math.PI/2;g.add(collar);
 const neck=new THREE.Mesh(new THREE.CylinderGeometry(.075,.085,.16,14),skin);neck.position.y=1.53;g.add(neck);
 const head=new THREE.Mesh(new THREE.SphereGeometry(.17,24,20),skin);head.scale.set(.91,1.12,.90);head.position.set(0,1.75,.015);head.castShadow=true;g.add(head);
 // ears, hair cap, brows and eyes add facial definition
 for(const side of [-1,1]){
  const ear=new THREE.Mesh(new THREE.SphereGeometry(.035,12,10),skin);ear.position.set(side*.16,1.75,.005);g.add(ear);
  const eye=new THREE.Mesh(new THREE.SphereGeometry(.014,10,8),black);eye.position.set(side*.055,1.78,.164);g.add(eye);
  const brow=new THREE.Mesh(new THREE.BoxGeometry(.045,.012,.012),hair);brow.position.set(side*.055,1.81,.16);g.add(brow);
 }
 const hairCap=new THREE.Mesh(new THREE.SphereGeometry(.174,20,12,0,Math.PI*2,0,Math.PI*.58),hair);hairCap.position.set(0,1.82,-.008);g.add(hairCap);
 const nose=new THREE.Mesh(new THREE.SphereGeometry(.022,10,8),skin);nose.position.set(0,1.735,.17);g.add(nose);
 // trousers, knees and shoes; two articulated legs
 for(const side of [-1,1]){
  const hip=[side*.105,.91,0],knee=[side*.13,.49,.025],ankle=[side*.14,.13,.05];
  limbBetween(g,hip,knee,.095,pants);limbBetween(g,knee,ankle,.075,pants);
  const foot=new THREE.Mesh(new THREE.BoxGeometry(.16,.09,.28),shoe);foot.position.set(side*.14,.075,.13);foot.castShadow=true;g.add(foot);
 }
 // arms with shoulder, elbow, forearm and hands; relaxed / operating pose
 for(const side of [-1,1]){
  const shoulder=[side*.22,1.35,0];
  const elbow=pose==='operating'?[side*.36,1.12,.28]:[side*.36,1.05,.04];
  const hand=pose==='operating'?[side*.28,1.12,.55]:[side*.43,.78,.08];
  limbBetween(g,shoulder,elbow,.075,top);limbBetween(g,elbow,hand,.055,top);
  const palm=new THREE.Mesh(new THREE.SphereGeometry(.065,12,10),skin);palm.position.set(...hand);g.add(palm);
  for(let f=0;f<3;f++)limbBetween(g,[hand[0]+(f-1)*.018,hand[1]-.015,hand[2]],[hand[0]+(f-1)*.022,hand[1]-.07,hand[2]+.015],.012,skin);
 }
 // safety helmet: hard shell + brim, not a floating sphere
 const helmetShell=new THREE.Mesh(new THREE.SphereGeometry(.205,24,14,0,Math.PI*2,0,Math.PI/2),amber);helmetShell.scale.set(1.05,.72,1.0);helmetShell.position.set(0,1.91,0);g.add(helmetShell);
 const brim=new THREE.Mesh(new THREE.CylinderGeometry(.225,.225,.025,24),amber);brim.position.set(0,1.88,0);g.add(brim);
 // small reflective vest strips
 for(const yy of [1.05,1.24]){const strip=new THREE.Mesh(new THREE.BoxGeometry(.40,.035,.012),mat(0xe7d27b,.1,.45));strip.position.set(0,yy,.225);g.add(strip);}
 return g;
}
const people=[makePerson(-10,-1.2,0x286b87,'operating'),makePerson(10,-1.5,0x6a596f,'standing'),makePerson(-13,4,0x326e63,'standing')];
// Ceiling-mounted camera viewing frustum hints
const frustumMat=new THREE.LineBasicMaterial({color:0x16d9df,transparent:true,opacity:.18});
for(const [x,z] of [[-15,-9],[15,-9]]){const geo=new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x,5.3,z),new THREE.Vector3(x-2,1.0,z+3),new THREE.Vector3(x+2,1.0,z+3),new THREE.Vector3(x,5.3,z)]);scene.add(new THREE.Line(geo,frustumMat));}

let patrol=false, alarm=false, taskNo=826;
window.addEventListener('reset-twin-camera',()=>{camera.position.copy(defaultPos);controls.target.copy(defaultTarget);controls.update();});
window.addEventListener('twin-patrol',e=>{patrol=!!e.detail;});
let last=0,lastSceneFrame=0,sceneRaf=0;
function animate(t){
 sceneRaf=requestAnimationFrame(animate);
 // 场景以约30FPS更新，降低持续WebGL绘制对CPU/GPU的占用；页面切到后台时跳过绘制。
 if(document.hidden||t-lastSceneFrame<33)return;
 lastSceneFrame=t;
 const sec=t*.001;
 stations.forEach((lamp,i)=>{if(lamp.material && lamp.material.emissive) lamp.material.emissiveIntensity=.55+.25*Math.sin(sec*2+i*.4);});
 if(patrol){people[0].position.x=-10+Math.sin(sec*.55)*2.3;people[0].position.z=-1.2+Math.cos(sec*.55)*1.0;}
 controls.update();renderer.render(scene,camera);
}
sceneRaf=requestAnimationFrame(animate);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&sceneRaf===0){lastSceneFrame=0;sceneRaf=requestAnimationFrame(animate);}});
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);lastSceneFrame=0;});
</script>

<script type="module">
import * as T from 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';
import {OrbitControls} from 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js';
let tool3d=null,tool3dResizeObserver=null;
function initToolSetter3D(){
 const canvas=document.getElementById('tool3DCanvas'); if(!canvas)return;if(tool3d){tool3d.resize();tool3d.startAnimation();return;}
 const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,stencil:false,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.outputColorSpace=T.SRGBColorSpace;
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.00;
 const scene=new T.Scene();scene.background=new T.Color(0xf1f4f6);scene.fog=new T.Fog(0xf1f4f6,34,78);
 const camera=new T.PerspectiveCamera(32,canvas.clientWidth/canvas.clientHeight,.1,100);camera.position.set(10.5,7.2,11.8);
 const controls=new OrbitControls(camera,canvas);controls.enableDamping=true;controls.dampingFactor=.055;controls.target.set(0,2.35,.05);controls.minDistance=7;controls.maxDistance=19;controls.maxPolarAngle=Math.PI*.49;
 const mat=(color,metalness=.3,roughness=.4,extra={})=>new T.MeshStandardMaterial({color,metalness,roughness,...extra});
 const shell=mat(0xdde4e7,.30,.34),shellLight=mat(0xf3f6f7,.24,.34),shellDark=mat(0x9dabb2,.55,.34),graphite=mat(0x74828a,.55,.34),steel=mat(0xaab6bc,.75,.3),steelBright=mat(0xd7e0e3,.8,.24),rail=mat(0xb6c1c6,.7,.3),rubber=mat(0x6f7c84,.15,.7),glass=new T.MeshPhysicalMaterial({color:0xd4e9f0,metalness:.1,roughness:.06,transparent:true,opacity:.30,clearcoat:1}),cyan=mat(0x20cce0,.35,.22,{emissive:0x087b94,emissiveIntensity:.28}),amber=mat(0xe8aa36,.22,.35);
 function box(p,x,y,z,w,h,d,m,bevel=false){const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;p.add(o);return o;}
 function cyl(p,x,y,z,r1,r2,h,m,n=32){const o=new T.Mesh(new T.CylinderGeometry(r1,r2,h,n),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;p.add(o);return o;}
 function rod(p,a,b,r,m){const A=new T.Vector3(...a),B=new T.Vector3(...b),v=B.clone().sub(A);const o=new T.Mesh(new T.CylinderGeometry(r,r,v.length(),16),m);o.position.copy(A.add(B).multiplyScalar(.5));o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());o.castShadow=true;p.add(o);return o;}
 function line(p,a,b,r,m){const g=new T.BufferGeometry().setFromPoints([new T.Vector3(...a),new T.Vector3(...b)]);const o=new T.Line(g,new T.LineBasicMaterial({color:m,transparent:true,opacity:.7}));p.add(o);return o;}
 // OPEN-FRAME 3-AXIS VERTICAL MACHINING CENTRE — rebuilt to match the user's reference
 // Coordinate convention: X = left/right (world X), Y = front/back (world Z), Z = spindle up/down (world Y).
 scene.background=new T.Color(0xf1f4f6);scene.fog=new T.Fog(0xf1f4f6,34,78);
 camera.position.set(10.5,7.2,11.8);controls.target.set(0,2.35,.05);controls.minDistance=7.5;controls.maxDistance=20;
 scene.add(new T.HemisphereLight(0xffffff,0xdde5e9,2.4));
 const key=new T.DirectionalLight(0xfff6ea,2.15);key.position.set(-8,13,9);key.castShadow=true;key.shadow.mapSize.set(512,512);key.shadow.camera.left=-8;key.shadow.camera.right=8;key.shadow.camera.top=8;key.shadow.camera.bottom=-8;key.shadow.camera.near=1;key.shadow.camera.far=34;key.shadow.bias=-0.0006;key.shadow.normalBias=0.02;scene.add(key);
 const fill=new T.DirectionalLight(0xdfeef6,1.0);fill.position.set(8,7,-7);scene.add(fill);
 const rim=new T.DirectionalLight(0xffffff,.95);rim.position.set(-2,8,-8);scene.add(rim);
 const inner=new T.PointLight(0xeaf8ff,7,10);inner.position.set(0,4.2,.25);scene.add(inner);
 // Floor and realistic industrial ground plane
 const floor=box(scene,0,-.24,0,20,.35,16,mat(0xdde3e6,.08,.86));floor.receiveShadow=true;
 const grid=new T.GridHelper(20,40,0x93a9b4,0xc4d0d6);grid.position.y=-.055;grid.material.transparent=true;grid.material.opacity=.45;scene.add(grid);
 // Wide cast-iron base and levelling feet
 box(scene,0,.28,-.65,8.25,.62,7.30,graphite);
 box(scene,0,.62,-.65,8.05,.18,7.10,rail);
 box(scene,0,.76,-.65,7.82,.13,6.90,steel);
 box(scene,0,.85,-.65,7.55,.12,6.70,shellDark);
 for(const x of [-3.35,3.35])for(const z of [-3.20,1.90]){
  box(scene,x,.08,z,.62,.16,.62,graphite);
  cyl(scene,x,.015,z,.22,.25,.18,steel,24);
  cyl(scene,x,.12,z,.18,.18,.10,graphite,24);
 }
 // Rear vertical column: substantial one-piece casting, no enclosure, no sliding glass doors
 box(scene,0,3.42,-3.38,3.35,5.15,.98,shellDark);
 box(scene,0,3.48,-2.83,2.88,4.90,.18,shell);
 box(scene,0,5.99,-3.30,3.62,.34,1.18,shellLight);
 // Column side ribs and machined front mounting face
 for(const x of [-1.52,1.52]){
  box(scene,x,3.45,-2.77,.22,4.65,.32,steel);
  box(scene,x,3.45,-2.57,.10,4.42,.10,rail);
 }
 box(scene,0,3.55,-2.67,1.72,4.42,.12,steel);
 // Z axis guide rails, blocks, ballscrew and servo motor mounted to the column
 // Z-axis guideways and bearing blocks are placed OUTSIDE the spindle-head envelope.
 // A rear carriage plate physically bridges the guide blocks to the moving head.
 for(const x of [-1.18,1.18]){
  box(scene,x,3.57,-2.54,.15,4.25,.14,steelBright);
  box(scene,x,3.57,-2.44,.075,4.02,.065,rail);
  // Bearing blocks are attached to the moving Z-axis carriage below, not fixed along the rail.
 }
 rod(scene,[0,1.48,-2.31],[0,5.78,-2.31],.065,steelBright);
 cyl(scene,0,5.88,-2.31,.25,.25,.34,graphite,28);
 cyl(scene,0,6.10,-2.31,.18,.18,.14,steel,24);
 // Y-axis fixed precision rails on the base, running front-to-back (world Z)
 for(const x of [-2.38,2.38]){
  box(scene,x,1.02,.05,.24,.18,3.72,steel);
  box(scene,x,1.13,.05,.12,.065,3.48,steelBright);
  for(let z=-1.48;z<=1.55;z+=.38)box(scene,x,1.19,z,.19,.10,.24,graphite);
 }
 // Y-axis moving saddle, lower layer. This whole assembly travels front/back.
 const ySaddle=new T.Group();ySaddle.position.set(0,0,0);scene.add(ySaddle);
 box(ySaddle,0,1.30,0,5.45,.28,2.58,graphite);
 box(ySaddle,0,1.46,0,5.18,.12,2.42,steel);
 for(const x of [-2.30,2.30]){
  for(const z of [-.88,.88]){
   box(ySaddle,x,1.54,z,.46,.18,.62,steel);
   box(ySaddle,x,1.65,z,.26,.07,.44,steelBright);
  }
 }
 // Y ballscrew with end bearing blocks
 rod(ySaddle,[0,1.40,-1.12],[0,1.40,1.12],.052,steelBright);
 box(ySaddle,0,1.40,-1.22,.48,.38,.28,graphite);
 box(ySaddle,0,1.40,1.22,.48,.38,.28,graphite);
 // X-axis guideways and ballscrew mounted ON the moving Y saddle
 for(const z of [-.92,.92]){
  box(ySaddle,0,1.66,z,5.38,.15,.22,steel);
  box(ySaddle,0,1.76,z,5.12,.055,.10,steelBright);
  for(let x=-2.35;x<=2.35;x+=.46)box(ySaddle,x,1.82,z,.22,.10,.26,graphite);
 }
 rod(ySaddle,[-2.58,1.58,0],[2.58,1.58,0],.052,steelBright);
 // X-axis table carriage: upper layer travels left/right independently
 const carriage=new T.Group();carriage.position.set(0,0,0);ySaddle.add(carriage);
 box(carriage,0,1.82,0,4.18,.34,2.44,graphite);
 box(carriage,0,2.02,0,4.02,.12,2.34,steel);
 box(carriage,0,2.12,0,3.92,.10,2.24,steelBright);
 // Precision-ground table skin with REAL openings for the T-slots.
 // The slot voids are cut from the skin geometry, so no coplanar decorative faces can Z-fight.
 const tableShape=new T.Shape();
 tableShape.moveTo(-1.98,-1.14);tableShape.lineTo(1.98,-1.14);tableShape.lineTo(1.98,1.14);tableShape.lineTo(-1.98,1.14);tableShape.closePath();
 for(let z=-1.08;z<=1.081;z+=.36){
  const segments=Math.abs(z)<=.361?[[-1.84,-.76],[.76,1.84]]:[[-1.84,1.84]];
  for(const [x1,x2] of segments){
   const h=new T.Path();
   h.moveTo(x1,z-.0375);h.lineTo(x1,z+.0375);h.lineTo(x2,z+.0375);h.lineTo(x2,z-.0375);h.closePath();
   tableShape.holes.push(h);
  }
 }
 const tableSkinGeometry=new T.ExtrudeGeometry(tableShape,{depth:.03,bevelEnabled:false,curveSegments:1});
 tableSkinGeometry.rotateX(-Math.PI/2);
 const tableSkin=new T.Mesh(tableSkinGeometry,steelBright);
 tableSkin.position.y=2.171;tableSkin.castShadow=false;tableSkin.receiveShadow=false;carriage.add(tableSkin);
 // Recessed T-slot floors sit clearly BELOW the table top (top surface Y=2.201).
 // There is now a real geometric gap between each slot floor and the table skin.
 for(let z=-1.08;z<=1.081;z+=.36){
  const segments=Math.abs(z)<=.361?[[-1.30,1.08],[1.30,1.08]]:[[0,3.68]];
  for(const [cx,length] of segments){
   const groove=box(carriage,cx,2.178,z,length,.012,.060,graphite);
   groove.castShadow=false;groove.receiveShadow=false;
   const inlay=box(carriage,cx,2.185,z,length-.14,.002,.014,steelBright);
   inlay.castShadow=false;inlay.receiveShadow=false;
  }
 }
 // T-slot end details and table clamps
 for(const x of [-1.78,1.78])for(const z of [-.90,.90]){
  cyl(carriage,x,2.19,z,.055,.055,.045,graphite,16);
  cyl(carriage,x,2.23,z,.032,.032,.035,steelBright,16);
 }
 // Raw rectangular stock and visibly different machined-metal finishes.
 // The raw blank sits directly on the continuous table skin; machining replaces its geometry.
 const stockMat=mat(0x71858d,.52,.34);
 const machinedEdgeMat=mat(0x547984,.82,.22);
 const machinedFaceMat=mat(0xb9cbd0,.88,.20);
 const workpiece=box(carriage,0,2.421,-.10,1.50,.44,.72,stockMat);
 workpiece.visible=true;
 workpiece.name='CNC blank - rounded flange / raised-island stock';
 function roundedShape(w,d,r){
  const a=w/2,b=d/2,rr=Math.min(r,a-.001,b-.001),sh=new T.Shape();
  sh.moveTo(-a+rr,-b);sh.lineTo(a-rr,-b);sh.quadraticCurveTo(a,-b,a,-b+rr);sh.lineTo(a,b-rr);sh.quadraticCurveTo(a,b,a-rr,b);sh.lineTo(-a+rr,b);sh.quadraticCurveTo(-a,b,-a,b-rr);sh.lineTo(-a,-b+rr);sh.quadraticCurveTo(-a,-b,-a+rr,-b);return sh;
 }
 function roundedExtrusion(w,d,r,depth){
  const g=new T.ExtrudeGeometry(roundedShape(w,d,r),{depth,bevelEnabled:false,curveSegments:28});g.rotateX(-Math.PI/2);return g;
 }
 const pocketMat=mat(0x344b54,.86,.30),islandMat=mat(0xb9cbd0,.92,.18);
 const initialFloorShape=roundedShape(1.18,.56,.17),initialFloorHole=roundedShape(1.17,.55,.16);initialFloorShape.holes.push(initialFloorHole);
 const pocketRing=new T.Mesh(new T.ExtrudeGeometry(initialFloorShape,{depth:.002,bevelEnabled:false,curveSegments:28}),pocketMat);
 pocketRing.geometry.rotateX(-Math.PI/2);pocketRing.position.set(0,2.201,0);pocketRing.visible=false;pocketRing.castShadow=false;pocketRing.receiveShadow=false;carriage.add(pocketRing);
 const centerBoss=new T.Mesh(roundedExtrusion(1.18,.56,.17,.358),islandMat);
 centerBoss.position.set(0,2.201,0);centerBoss.visible=false;centerBoss.castShadow=false;centerBoss.receiveShadow=false;carriage.add(centerBoss);
 workpiece.userData={minX:-.75,maxX:.75,minZ:-.46,maxZ:.26,topY:2.641};
 let cncCorner=-1,cncHX=-1,cncHZ=-1;
 window.cncStockPlaced=true;
 function makeMachinedGeometry(corner,hx,hz){
  const a=.75,b=.36,r=Math.max(.002,Math.min(.285,corner)),sh=new T.Shape();
  sh.moveTo(-a+r,-b);sh.lineTo(a-r,-b);sh.quadraticCurveTo(a,-b,a,-b+r);sh.lineTo(a,b-r);sh.quadraticCurveTo(a,b,a-r,b);sh.lineTo(-a+r,b);sh.quadraticCurveTo(-a,b,-a,b-r);sh.lineTo(-a,-b+r);sh.quadraticCurveTo(-a,-b,-a+r,-b);
  if(hx>.008&&hz>.008){const hole=new T.Path();hole.absellipse(0,0,hx,hz,0,Math.PI*2,true,0);sh.holes.push(hole);}
  const g=new T.ExtrudeGeometry(sh,{depth:.44,bevelEnabled:true,bevelSegments:3,steps:1,bevelSize:.018,bevelThickness:.018,curveSegments:36});g.rotateX(-Math.PI/2);g.translate(0,-.22,0);return g;
 }
 function makeModeTwoBaseGeometry(corner){
  // The pocket is cut out of the stock body. The pocket floor and central island are separate solids.
  const shape=roundedShape(1.50,.72,Math.max(.002,Math.min(.285,corner)));
  shape.holes.push(roundedShape(1.18,.56,.17));
  const g=new T.ExtrudeGeometry(shape,{depth:.358,bevelEnabled:false,curveSegments:32});
  g.rotateX(-Math.PI/2);g.translate(0,-.22,0);return g;
 }
 function setMachinedGeometry(corner,hx,hz,force=false,mode=1,ringProgress=0,bossProgress=0){
  if(!force&&Math.abs(corner-cncCorner)<.014&&Math.abs(hx-cncHX)<.014&&Math.abs(hz-cncHZ)<.014&&Math.abs(ringProgress-(pocketRing.userData.progress||0))<.014&&Math.abs(bossProgress-(centerBoss.userData.progress||0))<.014)return;
  const two=mode===2&&ringProgress>0;
  const g=two?makeModeTwoBaseGeometry(corner):makeMachinedGeometry(corner,mode===2?0:hx,mode===2?0:hz);
  workpiece.geometry.dispose();workpiece.geometry=g;workpiece.material=two?machinedFaceMat:[machinedEdgeMat,machinedFaceMat];workpiece.position.set(0,2.421,-.10);
  if(two){
   const innerW=1.18-.60*ringProgress,innerD=.56-.28*ringProgress,innerR=.17-.07*ringProgress;
   const floorShape=roundedShape(1.18,.56,.17),floorHole=roundedShape(innerW,innerD,innerR);floorShape.holes.push(floorHole);
   pocketRing.geometry.dispose();pocketRing.geometry=new T.ExtrudeGeometry(floorShape,{depth:.002,bevelEnabled:false,curveSegments:28});pocketRing.geometry.rotateX(-Math.PI/2);
   pocketRing.position.set(0,2.201,0);pocketRing.visible=ringProgress>.002;pocketRing.userData.progress=ringProgress;
   centerBoss.geometry.dispose();centerBoss.geometry=roundedExtrusion(innerW,innerD,innerR,.358);
   centerBoss.position.set(0,2.201,0);centerBoss.visible=bossProgress>.002;centerBoss.userData.progress=bossProgress;
  }else{
   pocketRing.visible=false;centerBoss.visible=false;
   pocketRing.userData.progress=0;centerBoss.userData.progress=0;
  }
  cncCorner=corner;cncHX=hx;cncHZ=hz;
 }
 function resetMachinedGeometry(){
  workpiece.geometry.dispose();workpiece.geometry=new T.BoxGeometry(1.50,.44,.72);workpiece.material=stockMat;workpiece.position.set(0,2.421,-.10);
  pocketRing.visible=false;centerBoss.visible=false;
  pocketRing.userData.progress=0;centerBoss.userData.progress=0;
  cncCorner=cncHX=cncHZ=-1;
 }
 ySaddle.traverse(o=>{if(o.isMesh){o.castShadow=false;o.receiveShadow=false;}});
 workpiece.castShadow=true;workpiece.receiveShadow=false;
 // Z-axis moving spindle head. The head, spindle, tool holder and cutter move together.
 const zAxis=new T.Group();zAxis.position.set(0,.35,-.10);scene.add(zAxis);
 // Compact moving Z-axis bearing blocks and narrow bridge arms.
 // The bearing blocks travel with the spindle head on the two fixed vertical guide rails.
 // Bridge arms replace the two oversized black cuboids that intersected the housing.
 for(const side of [-1,1]){
  box(zAxis,side*1.18,4.55,-2.33,.24,.56,.22,steel);
  box(zAxis,side*1.18,4.55,-2.19,.18,.36,.08,graphite);
  box(zAxis,side*1.00,4.55,-1.54,.14,.18,1.58,steel);
  box(zAxis,side*1.00,4.55,-1.54,.055,.10,1.50,steelBright);
 }
 box(zAxis,0,4.55,-.04,1.86,1.72,1.42,shellDark);
 box(zAxis,0,4.55,.72,1.58,1.42,.12,shell);
 box(zAxis,0,4.55,.80,1.32,1.12,.06,steel);
 for(const x of [-.70,.70])box(zAxis,x,4.55,.87,.08,1.26,.08,graphite);
 // Realistic spindle nose, tapered tool holder, collet nut and short end mill.
 const spindleMat=mat(0x82949a,.90,.20),holderMat=mat(0x344750,.88,.22),cutterMat=mat(0x9aaeb3,.94,.16);
 cyl(zAxis,0,5.52,-.04,.55,.55,.42,graphite,36);
 cyl(zAxis,0,5.25,-.04,.46,.48,.22,spindleMat,36);
 cyl(zAxis,0,4.62,.10,.43,.48,.72,spindleMat,36);
 cyl(zAxis,0,4.22,.10,.34,.40,.18,holderMat,32);
 cyl(zAxis,0,4.04,.10,.255,.30,.20,spindleMat,32);
 cyl(zAxis,0,3.88,.10,.205,.245,.14,holderMat,32);
 cyl(zAxis,0,3.76,.10,.145,.19,.12,spindleMat,28);
 cyl(zAxis,0,3.66,.10,.105,.145,.10,holderMat,24);
 // Smooth, compact end mill: no external spiral decoration or protruding helical tubes.
 const toolBody=cyl(zAxis,0,3.18,.10,.058,.058,.88,cutterMat,24);
 cyl(zAxis,0,3.62,.10,.115,.115,.08,holderMat,24);
 const toolTip=new T.Mesh(new T.ConeGeometry(.056,.12,24),cutterMat);toolTip.position.set(0,2.70,.10);toolTip.rotation.z=Math.PI;zAxis.add(toolTip);
 const toolRotatingParts=[toolBody,toolTip];
 // Twin coolant nozzles and flexible coolant hoses
 const hoseMat=mat(0x17232a,.38,.36);
 const hosePts=[new T.Vector3(.62,5.12,.72),new T.Vector3(.82,4.88,.55),new T.Vector3(.76,4.28,.34),new T.Vector3(.42,3.95,.20)];
 const coolant=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(hosePts),40,.055,12,false),hoseMat);
 coolant.material.transparent=true;coolant.material.opacity=.72;zAxis.add(coolant);
 rod(zAxis,[.68,4.22,.70],[.30,3.42,.24],.045,steel);
 rod(zAxis,[.70,4.18,.70],[.34,3.34,.24],.022,cyan);
 // Removed the standalone table-mounted circular tool setter at the user's request.
 // Table way covers: segmented telescopic guards, visibly connected to the saddle
 for(const x of [-2.48,2.48]){
  for(let i=0;i<9;i++){
   const z=-1.35+i*.31;
   box(ySaddle,x,1.52,z,.30,.22,.045,graphite);
   box(ySaddle,x,1.64,z,.30,.025,.025,steelBright);
  }
 }
 // Column-mounted cable carrier, routed beside rather than through the spindle
 const chainPts=[new T.Vector3(1.25,5.55,-2.33),new T.Vector3(1.55,5.20,-2.07),new T.Vector3(1.55,3.75,-1.95),new T.Vector3(1.25,3.25,-1.80)];
 const cable=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(chainPts),36,.07,10,false),graphite);scene.add(cable);
 for(let i=0;i<15;i++)box(scene,1.53,5.12-i*.12,-1.97,.14,.045,.14,steel);
 // Base-side electrical cabinet, separated from the machining envelope (no front glass enclosure)
 box(scene,-3.45,1.82,-1.18,1.02,1.72,1.42,shell);
 box(scene,-3.45,1.82,-.44,.88,1.42,.055,graphite);
 box(scene,-3.45,1.82,-.40,.76,1.26,.025,mat(0x1b3440,.42,.24));
 for(let i=0;i<8;i++)box(scene,-3.45,1.34+i*.14,-.36,.56,.025,.025,steel);
 // Compact control pendant on the right side of the machine
 const pendant=new T.Group();pendant.position.set(3.78,3.02,.62);pendant.rotation.y=-.18;scene.add(pendant);
 box(pendant,0,0,0,.62,1.12,.20,graphite);
 box(pendant,0,.25,.115,.48,.40,.035,mat(0x102c39,.5,.18));
 box(pendant,0,.25,.14,.42,.32,.018,mat(0x1b7182,.3,.22,{emissive:0x0a4251,emissiveIntensity:.55}));
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)cyl(pendant,-.15+j*.15,-.18-i*.13,.14,.027,.027,.03,[amber,steelBright,cyan][(i+j)%3],16);
 // Work light and status beacon on the column crown
 box(scene,0,6.22,-1.10,2.55,.12,.18,steelBright);
 const workLamp=new T.PointLight(0xd7f4ff,1.1,3.4);workLamp.position.set(0,5.65,.55);scene.add(workLamp);
 cyl(scene,1.28,6.25,-1.55,.11,.11,.12,graphite,20);
 const beaconGreen=cyl(scene,1.28,6.40,-1.55,.085,.085,.13,mat(0x164b3d,.18,.28,{emissive:0x24d99b,emissiveIntensity:.9}),20);
 const beaconAmber=cyl(scene,1.28,6.56,-1.55,.085,.085,.13,mat(0x5a421c,.18,.28,{emissive:0xffb83f,emissiveIntensity:.08}),20);
 const beaconRed=cyl(scene,1.28,6.72,-1.55,.085,.085,.13,mat(0x501e27,.18,.28,{emissive:0xff4e60,emissiveIntensity:.08}),20);
 beaconGreen.visible=false;beaconAmber.visible=false;beaconRed.visible=false;
 const beaconGlow=new T.PointLight(0x35dfaa,0,2.4);beaconGlow.position.set(1.28,6.48,-1.55);scene.add(beaconGlow);
 const setBeaconState=(state)=>{
  const lamps={green:beaconGreen,amber:beaconAmber,red:beaconRed};
  Object.entries(lamps).forEach(([name,lamp])=>{
   const active=name===state;
   lamp.material.emissiveIntensity=active?1.25:.06;
   lamp.material.color.setHex(name==='green'?(active?0x35dfaa:0x164b3d):name==='amber'?(active?0xffbd4d:0x5a421c):(active?0xff5367:0x501e27));
  });
  beaconGlow.color.setHex(state==='green'?0x35dfaa:state==='amber'?0xffbd4d:0xff5367);
  beaconGlow.intensity=state==='red'?2.0:state==='amber'?1.5:1.0;
 };
 // Visible bolts and machined seams on castings
 for(const x of [-1.45,1.45])for(const y of [1.42,5.40])cyl(scene,x,y,-2.60,.045,.045,.04,steelBright,16);
 for(const x of [-3.35,3.35])for(const z of [-1.8,1.8])cyl(scene,x,.91,z,.045,.045,.035,steelBright,16);
 // Enclosed VMC-style sheet-metal cabinet inspired by the supplied reference.
 // Solid painted panels, angular shoulders, central glazed sliding doors and a right-side CNC pendant.
 const toolGuardGroup=new T.Group();toolGuardGroup.name="VMC sheet-metal safety enclosure";scene.add(toolGuardGroup);
 const guardWhite=mat(0xeef2f3,.26,.36),guardWhiteTop=mat(0xfbfcfc,.20,.38),guardSide=mat(0xd3dcdf,.42,.34),guardCharcoal=mat(0x8e9ba2,.55,.34),guardBlack=mat(0x5d6a71,.5,.32),guardGlass=new T.MeshPhysicalMaterial({color:0xdfeef5,metalness:.06,roughness:.04,transparent:true,opacity:.20,clearcoat:1,clearcoatRoughness:.04,depthWrite:false,side:T.DoubleSide}),guardOrange=mat(0xe87527,.28,.34),screenMat=mat(0x123746,.36,.2,{emissive:0x0b5368,emissiveIntensity:.35});
 // 顶部单只红色报警灯：装在机床外壳右上角外侧（真机同款，只有一个灯）
 const alarmTower=new T.Group();alarmTower.position.set(4.32,6.62,3.28);toolGuardGroup.add(alarmTower);
 cyl(alarmTower,0,.045,0,.20,.24,.10,guardCharcoal,20);
 cyl(alarmTower,0,.17,0,.045,.045,.22,guardBlack,14);
 const lampOf=c=>new T.MeshStandardMaterial({color:c,emissive:c,emissiveIntensity:.10,roughness:.28,metalness:.12,transparent:true,opacity:.94});
 const lampRed=new T.Mesh(new T.SphereGeometry(.155,24,16,0,Math.PI*2,0,Math.PI*.62),lampOf(0xdd3324));lampRed.position.y=.40;alarmTower.add(lampRed);
 cyl(alarmTower,0,.28,0,.158,.158,.05,guardBlack,24);
 cyl(alarmTower,0,.455,0,.158,.128,.055,guardCharcoal,24);
 alarmTower.scale.setScalar(1.38);
 const lampGlow=new T.PointLight(0xff4b39,.30,3.4,2);lampGlow.position.y=.40;alarmTower.add(lampGlow);
 // 圆形刀路吃刀后在工件顶面留下的环形刀痕（随工作台一起动）
 let cutRing=null,pocketGrp=null;
 function ensureCutRing(){
  if(cutRing)return cutRing;
  const g=new T.RingGeometry(.90,1,140);
  const m=new T.MeshBasicMaterial({color:0x1d2328,transparent:true,opacity:.92,side:T.DoubleSide,depthWrite:false});
  cutRing=new T.Mesh(g,m);cutRing.rotation.x=-Math.PI/2;cutRing.position.y=2.6465;cutRing.visible=false;carriage.add(cutRing);
  return cutRing;
 }
 let alarmState='green',alarmPhase=0;
 function setAlarmState(v){alarmState=v||'green';}
 // Heavy lower machine plinth and dark separation seam.
 box(toolGuardGroup,0,1.00,-.65,9.12,.62,7.50,guardCharcoal);
 box(toolGuardGroup,0,1.34,-.65,8.96,.18,7.30,guardSide);
 box(toolGuardGroup,0,1.48,-.65,8.88,.12,7.24,guardBlack);
 box(toolGuardGroup,0,1.60,-.65,8.78,.14,7.18,guardWhite);
 // Upper cabinet roof and raised spindle-motor cover.
 box(toolGuardGroup,0,6.48,-.65,9.12,.38,7.50,guardWhiteTop);
 box(toolGuardGroup,0,6.70,-.65,8.72,.10,7.10,guardSide);
 box(toolGuardGroup,-.78,6.91,-.72,2.12,.48,1.82,guardWhiteTop);
 box(toolGuardGroup,-.78,7.16,-.72,1.92,.08,1.62,guardSide);
 // Rear and side sheet-metal walls; narrow inset windows retain a real enclosure appearance.
 box(toolGuardGroup,0,4.02,-3.98,8.82,4.82,.18,guardSide);
 box(toolGuardGroup,-4.43,4.02,-.65,.18,4.82,7.50,guardWhite);
 box(toolGuardGroup,4.43,4.02,-.65,.18,4.82,7.50,guardWhite);
 box(toolGuardGroup,-4.325,4.08,0,.035,3.42,2.82,guardGlass);
 box(toolGuardGroup,4.325,4.08,-.18,.035,3.32,2.58,guardGlass);
 for(const x of [-4.30,4.30])for(const z of [-4.25,2.95])box(toolGuardGroup,x,4.02,z,.10,4.68,.10,guardSide);
 // Front left cast-style cover with a sloped shoulder and slim vertical inspection window.
 box(toolGuardGroup,-3.28,3.98,2.76,2.18,4.70,.24,guardWhiteTop);
 const leftShoulder=box(toolGuardGroup,-3.28,6.15,2.75,2.30,.46,.34,guardSide);leftShoulder.rotation.z=-.10;
 box(toolGuardGroup,-4.16,4.05,2.91,.12,4.35,.055,guardOrange);
 box(toolGuardGroup,-3.28,4.08,2.91,.42,2.20,.055,guardBlack);
 box(toolGuardGroup,-3.28,4.08,2.945,.30,1.88,.025,guardGlass);
 box(toolGuardGroup,-3.28,4.08,2.97,.055,1.72,.018,guardSide);
 // Front right cabinet and control console housing.
 box(toolGuardGroup,3.27,3.98,2.76,2.20,4.70,.24,guardWhiteTop);
 const rightShoulder=box(toolGuardGroup,3.27,6.14,2.75,2.30,.42,.34,guardSide);rightShoulder.rotation.z=.08;
 // Recessed CNC display, bezel and keypad on the right front panel.
 box(toolGuardGroup,3.72,4.42,2.925,.78,1.42,.12,guardCharcoal);
 box(toolGuardGroup,3.72,4.72,3.00,.61,.54,.035,guardBlack);
 const opScreenMesh=box(toolGuardGroup,3.72,4.72,3.025,.53,.43,.018,screenMat);
 // 操作面板点击热区（透明，比屏幕稍微放大一点，方便点中）
 const opHit=new T.Mesh(new T.BoxGeometry(.94,.86,.06),new T.MeshBasicMaterial({transparent:true,opacity:0,depthWrite:false}));
 opHit.position.set(3.72,4.70,3.07);toolGuardGroup.add(opHit);
 for(let row=0;row<4;row++)for(let col=0;col<3;col++){
  box(toolGuardGroup,3.52+col*.18,4.28-row*.13,3.00,.105,.075,.035,(row===3&&col===0)?guardOrange:guardSide);
 }
 cyl(toolGuardGroup,3.48,3.73,3.00,.055,.055,.045,guardOrange,18);
 // Central twin sliding doors: split into two groups so the CNC simulator can slide them open on click.
 const toolDoorLeft=new T.Group(),toolDoorRight=new T.Group();
 toolDoorLeft.position.set(-.92,0,0);toolDoorRight.position.set(.92,0,0);
 toolGuardGroup.add(toolDoorLeft);toolGuardGroup.add(toolDoorRight);
 const toolDoorHome={left:-.92,right:.92};
 [[toolDoorLeft,-.92],[toolDoorRight,.92]].forEach(pair=>{
  const g=pair[0],side=pair[1];
  // 钣金门框（左右立边 + 上下横边）+ 一块整玻璃观察窗：和真机一样，关着门也能看进去
  box(g,-.755,4.05,2.70,.13,4.72,.17,guardWhite);
  box(g, .755,4.05,2.70,.13,4.72,.17,guardWhite);
  box(g,0,6.31,2.70,1.64,.16,.17,guardWhite);
  box(g,0,1.79,2.70,1.64,.26,.17,guardWhite);
  box(g,0,4.03,2.775,1.34,4.36,.018,guardGlass);
  // 玻璃四周的橡胶密封条
  box(g,0,6.215,2.782,1.36,.045,.026,guardBlack);
  box(g,0,1.855,2.782,1.36,.045,.026,guardBlack);
  box(g,-.675,4.03,2.782,.045,4.40,.026,guardBlack);
  box(g, .675,4.03,2.782,.045,4.40,.026,guardBlack);
  // 橙色拉手 + 拉手座
  const handleLocal=side<0?.80:-.80;
  box(g,handleLocal,4.05,2.715,.075,1.12,.095,guardOrange);
  box(g,handleLocal,4.05,2.782,.045,.88,.028,guardWhiteTop);
 });
 box(toolGuardGroup,0,3.98,2.91,.22,4.76,.17,guardSide);
 // Door tracks, lower safety rail and orange caution strip.
 box(toolGuardGroup,0,1.76,2.91,4.05,.12,.12,guardCharcoal);
 box(toolGuardGroup,0,6.28,2.91,4.05,.12,.12,guardSide);
 box(toolGuardGroup,0,1.91,2.92,4.08,.07,.035,guardOrange);
 // Corner seams and service-panel details.
 for(const x of [-4.28,4.28]){
  box(toolGuardGroup,x,3.98,2.91,.10,4.78,.12,guardSide);
  box(toolGuardGroup,x,6.28,2.91,.22,.16,.16,guardWhiteTop);
 }
 box(toolGuardGroup,-3.28,1.82,2.91,2.12,.10,.07,guardCharcoal);
 box(toolGuardGroup,3.27,1.82,2.91,2.12,.10,.07,guardCharcoal);
 // Simple model badge area (unbranded) and VMC class label.
 box(toolGuardGroup,-3.22,5.10,2.925,.82,.38,.035,guardWhite);
 box(toolGuardGroup,-3.22,5.10,2.95,.48,.055,.018,guardOrange);
 box(toolGuardGroup,3.05,2.02,2.925,.72,.22,.035,guardWhite);
 box(toolGuardGroup,3.05,2.02,2.95,.42,.06,.018,guardOrange);
 window.toolMachineGuardGroup=toolGuardGroup;
 // 外罩保持完整实心钣金（不做半透明、不拆面板）；需要看里面时把两扇防护门滑开
 const frontPanels=[];
 window.__setCutaway=function(v){doorTarget=v?1:0;};
 window.toolMachineGuardVisible=true;
 window.toggleToolMachineGuard=()=>{
   const group=window.toolMachineGuardGroup;if(!group)return;
   window.toolMachineGuardVisible=!window.toolMachineGuardVisible;
   group.visible=window.toolMachineGuardVisible;
   const button=document.getElementById("toolGuardToggle"),state=document.getElementById("toolGuardState");
   if(button){button.textContent=window.toolMachineGuardVisible?"移除机床外防护罩":"恢复机床外防护罩";button.classList.toggle("removed",!window.toolMachineGuardVisible);}
   if(state)state.textContent=window.toolMachineGuardVisible?"防护罩：已安装":"防护罩：已移除";
   if(typeof toast==="function")toast(window.toolMachineGuardVisible?"机床外防护罩已恢复":"机床外防护罩已移除，内部加工结构可见");
 };
 // A few restrained chips on the tray, avoiding clutter around the workpiece
 for(let i=0;i<10;i++){const chip=box(scene,Math.sin(i*2.4)*2.0,1.02,Math.cos(i*1.7)*1.25,.04,.015,.10,steel);chip.rotation.y=i*.73;}
 // XYZ axis visualization follows the real machine travel directions
 const axisLabels=new T.Group();scene.add(axisLabels);
 const axisSpecs=[
  {name:'X',desc:'左右 · 工作台',origin:new T.Vector3(-3.45,1.35,2.55),dir:new T.Vector3(1,0,0),length:2.55,color:0x2455ff},
  {name:'Y',desc:'前后 · 鞍座',origin:new T.Vector3(-3.55,1.18,-1.65),dir:new T.Vector3(0,0,1),length:3.05,color:0xffa51e},
  {name:'Z',desc:'上下 · 主轴箱',origin:new T.Vector3(2.20,2.25,-.55),dir:new T.Vector3(0,1,0),length:3.10,color:0xe52b2b}
 ];
 axisSpecs.forEach(spec=>{
  const arrow=new T.ArrowHelper(spec.dir,spec.origin,spec.length,spec.color,.38,.22);axisLabels.add(arrow);
  const cv=document.createElement('canvas');cv.width=320;cv.height=96;const cx=cv.getContext('2d');
  cx.fillStyle='#071923';cx.fillRect(0,0,320,96);cx.strokeStyle='#ffffff66';cx.lineWidth=3;cx.strokeRect(2,2,316,92);
  cx.fillStyle='#'+spec.color.toString(16).padStart(6,'0');cx.font='bold 52px Arial';cx.fillText(spec.name,16,64);
  cx.fillStyle='#e7f7fa';cx.font='bold 24px Arial';cx.fillText(spec.desc,104,59);
  const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;
  const sprite=new T.Sprite(new T.SpriteMaterial({map:tex,transparent:true,depthTest:false}));
  sprite.position.copy(spec.origin).add(spec.dir.clone().multiplyScalar(spec.length+.38));sprite.scale.set(1.02,.30,1);axisLabels.add(sprite);
 });
 const axisLine=(a,b,color)=>{const g=new T.BufferGeometry().setFromPoints([new T.Vector3(...a),new T.Vector3(...b)]);const m=new T.LineBasicMaterial({color,transparent:true,opacity:.95});axisLabels.add(new T.Line(g,m));};
 axisLine([-3.45,1.35,2.55],[2.30,1.35,2.55],0x2455ff);
 axisLine([-3.55,1.18,-1.65],[-3.55,1.18,1.55],0xffa51e);
 axisLine([2.20,2.25,-.55],[2.20,5.55,-.55],0xe52b2b);
 // Static geometry sanity checks. Values are in world units.
 const machineClearanceAudit={
  tableRearAtMaxY:-1.22-.78,
  guideBlockFront:-2.33+.11,
  guideToTable:Math.abs((-2.33+.11)-(-1.22-.78)),
  bracketBottom:.35+(4.25-2.85/2),
  stockTop:2.641,
  bracketToStock:.35+(4.25-2.85/2)-2.641,
  tableSkinTop:2.186+.03/2,
  stockBottom:2.421-.44/2,
  extrudedStockBottom:2.421-.22,
  extrudedStockTop:2.421+.22
 };
 window.toolMachineClearanceAudit=machineClearanceAudit;
 if(machineClearanceAudit.guideBlockFront<=machineClearanceAudit.tableRearAtMaxY||
    machineClearanceAudit.bracketToStock<=0||
    Math.abs(machineClearanceAudit.tableSkinTop-machineClearanceAudit.stockBottom)>.002||
    Math.abs(machineClearanceAudit.tableSkinTop-machineClearanceAudit.extrudedStockBottom)>.002){
  console.error('CNC static clearance audit failed',machineClearanceAudit);
 }else{
  console.info('CNC static clearance audit passed',machineClearanceAudit);
 }
 const X_AXIS_SCALE=.018,Y_AXIS_SCALE=.018,Z_AXIS_SCALE=.04375;
 let zTarget=8*Z_AXIS_SCALE,zCurrent=8*Z_AXIS_SCALE,xTarget=0,xCurrent=0,yTarget=0,yCurrent=0,phase='idle',rpm=0,spin=0;
 let doorOpen=0,doorTarget=0,coolantOn=false;
 let toolW=0,toolH=0;
 const resize=()=>{const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight);
  if(w===toolW&&h===toolH)return;toolW=w;toolH=h;
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.25));
  renderer.setSize(w,h,false);camera.clearViewOffset();camera.aspect=w/h;camera.updateProjectionMatrix();};
 let tool3dRAF=0,tool3dActive=false;
 function stopAnimation(){tool3dActive=false;if(tool3dRAF){cancelAnimationFrame(tool3dRAF);tool3dRAF=0;}}
 function startAnimation(){if(tool3dActive)return;tool3dActive=true;tool3dRAF=requestAnimationFrame(animate);}
 let tool3dLastFrame=0;
function animate(ts){if(!tool3dActive)return;tool3dRAF=requestAnimationFrame(animate);if(document.hidden||ts-tool3dLastFrame<33)return;tool3dLastFrame=ts;controls.update();xCurrent=xTarget;yCurrent=yTarget;carriage.position.x=xCurrent;ySaddle.position.z=yCurrent;zCurrent+=(zTarget-zCurrent)*.30;zAxis.position.y=zCurrent;spin+=((zTarget<-.02)?.105:(rpm?Math.min(.030,rpm*.000012):0))*(window.__cncSpinDir||1);toolRotatingParts.forEach(part=>part.rotation.y=spin);doorOpen+=(doorTarget-doorOpen)*.10;toolDoorLeft.position.x=toolDoorHome.left-doorOpen*1.06;toolDoorRight.position.x=toolDoorHome.right+doorOpen*1.06;alarmPhase+=.016;const blink=Math.sin(alarmPhase*7)>0;const lampE=alarmState==='red'?(blink?2.6:.20):(alarmState==='amber'?.95:.05);lampRed.material.emissiveIntensity=lampE;lampGlow.intensity=alarmState==='red'?(blink?1.7:.10):(alarmState==='amber'?.80:0);coolant.visible=coolantOn;if(pocketGrp&&pocketGrp.children.length){pocketRing.visible=false;centerBoss.visible=false;}renderer.render(scene,camera);}
 tool3dResizeObserver=new ResizeObserver(resize);tool3dResizeObserver.observe(canvas);
function cncPanelBand(cv){
  var er=cv.getBoundingClientRect(),W=Math.max(1,er.width),L=0,R=W;
  var cons=document.querySelector('#cncSim .cnc-console');
  if(cons){
    var pr=cons.getBoundingClientRect();
    var pl=Math.max(0,pr.left-er.left),prr=Math.min(W,pr.right-er.left);
    if(prr>L&&pl<R){
      if(pl>W*.42){R=Math.max(W*.35,pl);}
      else if(prr<W*.58){L=Math.min(W*.65,prr);}
      else if(pl>W-prr){R=Math.max(W*.35,pl);}
      else{L=Math.min(W*.65,prr);}
    }
  }
  return {fw:Math.max(.3,(R-L)/W),want:(((L+R)/2)/W)*2-1};
}
// 用投影偏移(setViewOffset)把画面整体推到面板留出的空档中心：测-改正，不依赖任何符号约定
function cncApplyBand(cam,cw,ch,wantX,measure){
  try{
    cam.clearViewOffset();cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
    var base=measure();
    var s0=48;
    cam.setViewOffset(cw,ch,s0,0,cw,ch);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
    var m2=measure();
    cam.setViewOffset(cw,ch,0,0,cw,ch);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
    var k=(m2-base)/s0;
    if(!isFinite(k)||Math.abs(k)<1e-9){cam.clearViewOffset();cam.updateProjectionMatrix();return;}
    var sh=(Number(wantX||0)-base)/k;
    sh=Math.max(-cw*0.75,Math.min(cw*0.75,sh));
    cam.setViewOffset(cw,ch,sh,0,cw,ch);
    cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
  }catch(e){window.__bandErr=String(e&&e.message||e);}
}
 tool3d={renderer,scene,camera,controls,zAxis,carriage,ySaddle,axisLabels,startAnimation,stopAnimation,setAxes(x,y){const dx=Number(x)*X_AXIS_SCALE,dy=Number(y)*Y_AXIS_SCALE;xTarget=Math.max(-1.45,Math.min(1.45,dx));yTarget=Math.max(-.78,Math.min(.78,dy));},setZ(v){var zv=Number(v);if(isNaN(zv))zv=0;zv=Math.max(-40,Math.min(30,zv));zTarget=Math.max(-.24,Math.min(1.05,zv*Z_AXIS_SCALE+.0006));},setCncPose(x,z,headY,r){xTarget=Math.max(-.92,Math.min(.92,x));yTarget=Math.max(-.48,Math.min(.48,z));zTarget=Math.max(-.65,Math.min(.20,headY));rpm=r||0;phase='milling';},setCncGeometry(c,hx,hz,force=false,mode=1,ringProgress=0,bossProgress=0){setMachinedGeometry(c,hx,hz,force,mode,ringProgress,bossProgress);},resetCncGeometry(){resetMachinedGeometry();},setStockPlaced(placed){workpiece.visible=true;pocketRing.visible=!!pocketRing.visible;centerBoss.visible=!!centerBoss.visible;},setPhase(v){phase=v;setBeaconState(v==='fault'?'red':(v==='near'||v==='contact'||v==='milling')?'amber':'green');},setRPM(v){rpm=v;},fitView(){const cw=Math.max(1,canvas.clientWidth),ch=Math.max(1,canvas.clientHeight);if(cw!==toolW||ch!==toolH){toolW=cw;toolH=ch;renderer.setSize(cw,ch,false);camera.aspect=cw/ch;camera.updateProjectionMatrix();}const box=new T.Box3().setFromObject(toolGuardGroup);if(!isFinite(box.min.x))return;const c=box.getCenter(new T.Vector3()),sz=box.getSize(new T.Vector3());camera.fov=39;const _band=cncPanelBand(canvas);const tanV=Math.tan(camera.fov*Math.PI/360),asp=Math.max(.45,camera.aspect*_band.fw);const halfH=Math.max(sz.y*.5,2.0)*1.04;const halfW=(sz.x*.70+sz.z*.70)*.5*1.00+.16;const d=Math.max(halfH/tanV,halfW/(tanV*asp));controls.target.set(c.x,c.y*.90,c.z);controls.maxDistance=Math.max(26,d*2.0);controls.minDistance=Math.min(7.5,d*.42);const dir=new T.Vector3(.26,.24,.94).normalize();camera.position.copy(controls.target).add(dir.multiplyScalar(d*.97));camera.lookAt(controls.target);camera.updateMatrixWorld(true);const vR=new T.Vector3().setFromMatrixColumn(camera.matrixWorld,0).normalize();const _mc=new T.Vector3(c.x,c.y*.90,c.z);cncApplyBand(camera,cw,ch,_band.want,function(){var p=_mc.clone().project(camera);return p.x;});camera.near=Math.max(.1,d*.015);camera.far=Math.max(120,d*8);camera.updateProjectionMatrix();controls.update();},setCoolant(v){coolantOn=!!v;},cutRingAt(mx,my,rMM){const c=ensureCutRing();const r=Math.max(.03,Number(rMM||16)*X_AXIS_SCALE);c.scale.set(r,r,r);c.position.set(0,2.6465,-.10);c.visible=true;},
 carvePocket(p,a0,da,rMM,dMM){try{
   var pr=Math.max(0.004,Math.min(1,Number(p||0)));
   var toolRmm=Number(window.__cncToolRmm||5);
   var Rmm=Math.abs(Number(rMM||12))+toolRmm;
   var R=Math.min(.30,Math.max(.04,Rmm*X_AXIS_SCALE));
   var RZ=Math.min(.30,Math.max(.04,Rmm*Y_AXIS_SCALE));
   var W=1.50,Dp=.72,H=.44,top=2.641,CZ=-.10;
   var dep=Math.max(.02,Math.min(H*.78,Math.abs(Number(dMM||4.5))*Z_AXIS_SCALE));
   var gen=Math.max(0,Math.round(Number(window.__pkGen||0)));
   var pk=gen*2000+((pr>=0.995)?999:Math.round(pr*400));
   if(pocketGrp&&pocketGrp.userData.pk===pk)return;
   if(pocketGrp&&(pocketGrp.userData.maxpk||0)>pk)return;
   if(pocketGrp)pocketGrp.userData.maxpk=Math.max(pk,pocketGrp.userData.maxpk||0);
   if(!pocketGrp){
     pocketGrp=new T.Group();
     var baseH=H-dep;
     var floorM=new T.MeshStandardMaterial({color:0x46575f,metalness:.40,roughness:.62});
     var b=new T.Mesh(new T.BoxGeometry(W,baseH,Dp),[stockMat,stockMat,floorM,stockMat,stockMat,stockMat]);
     b.position.set(0,top-dep-baseH/2-.004,CZ);pocketGrp.add(b);
     (workpiece.parent||scene).add(pocketGrp);workpiece.visible=false;
     try{if(centerBoss.parent)centerBoss.parent.remove(centerBoss);if(pocketRing.parent)pocketRing.parent.remove(pocketRing);centerBoss.visible=false;pocketRing.visible=false;}catch(e){}
   }
   pocketGrp.userData.pk=pk;
   // 老加工系统留下的“凸台/槽底环”会露在坑里，用新坑时一律藏掉
   try{pocketRing.visible=false;centerBoss.visible=false;}catch(e){}
   if(pocketGrp.userData.rim){pocketGrp.remove(pocketGrp.userData.rim);try{pocketGrp.userData.rim.geometry.dispose();}catch(e){}}
   var sh=new T.Shape();
   sh.moveTo(-W/2,-Dp/2);sh.lineTo(W/2,-Dp/2);sh.lineTo(W/2,Dp/2);sh.lineTo(-W/2,Dp/2);sh.lineTo(-W/2,-Dp/2);
   var a0n=Number(a0||0),a1=a0n+Number(da||0)*pr;
   var sgn=(Number(da||0)>=0)?1:-1;
   var rcmm=Math.abs(Number(rMM||12));
   var RoMm=rcmm+toolRmm;
   // 坑不能超出毛坯：面铣刀这种大直径要把外沿压在工件内，否则坑壁会伸到工件外面
   var maxRmm=Math.min(W*.40/X_AXIS_SCALE,Dp*.40/Y_AXIS_SCALE);
   if(RoMm>maxRmm)RoMm=maxRmm;
   pocketGrp.userData.endP=[rcmm*Math.cos(a1),rcmm*Math.sin(a1)];
   var MM=function(mx,my){return [-mx*X_AXIS_SCALE,my*Y_AXIS_SCALE];};
   var hole=new T.Path();
   var FULL=(pr>=0.995);
   var pts=[];var i,q,psi,t,aa,ab,aq;
   // 刀是走一圈圆弧：刀心半径 rcmm、刀具半径 toolRmm，所以真正被削掉的是“环带”，
   // 中间 rcmm-toolRmm 那一圈刀根本没碰到，必须留成凸台——以前把孔一路连回圆心，
   // 等于把刀没走过的中间那圈也挖了，看着就是“切削比刀快、切在前面等着”。
   var RiMm=Math.max(0,rcmm-toolRmm);
   var hasCore=(RiMm>0.6);
   var Riw=RiMm*X_AXIS_SCALE,RiwZ=RiMm*Y_AXIS_SCALE;
   if(FULL){
     var NS=128;
     for(q=0;q<NS;q++){aq=a0n+sgn*Math.PI*2*(q/NS);pts.push(MM(RoMm*Math.cos(aq),RoMm*Math.sin(aq)));}
     if(hasCore){
       for(q=NS-1;q>=0;q--){aq=a0n+sgn*Math.PI*2*(q/NS)+0.006*sgn;pts.push(MM(RiMm*Math.cos(aq),RiMm*Math.sin(aq)));}
     }
     hole.moveTo(pts[0][0],pts[0][1]);
     for(q=1;q<pts.length;q++){hole.lineTo(pts[q][0],pts[q][1]);}
   }else if(hasCore){
     var nS=Math.max(8,Math.min(150,Math.round(150*pr)));
     // 1) 起刀处：刀具轮廓从外壁绕到内壁
     for(q=0;q<=12;q++){psi=a0n+sgn*Math.PI*(q/12);pts.push(MM(rcmm*Math.cos(a0n)+toolRmm*Math.cos(psi),rcmm*Math.sin(a0n)+toolRmm*Math.sin(psi)));}
     // 2) 内壁：刀心弧内侧（半径 rcmm-toolRmm）
     for(i=0;i<=nS;i++){aa=a0n+(a1-a0n)*(i/nS);pts.push(MM(RiMm*Math.cos(aa),RiMm*Math.sin(aa)));}
     // 3) 当前刀位：刀具轮廓从内壁绕到外壁，刀齿就压在这条弧上
     for(q=0;q<=12;q++){psi=a1+sgn*Math.PI*(1-q/12);pts.push(MM(rcmm*Math.cos(a1)+toolRmm*Math.cos(psi),rcmm*Math.sin(a1)+toolRmm*Math.sin(psi)));}
     // 4) 外壁：回到起刀处
     for(i=nS;i>=0;i--){ab=a0n+(a1-a0n)*(i/nS);pts.push(MM(RoMm*Math.cos(ab),RoMm*Math.sin(ab)));}
     hole.moveTo(pts[0][0],pts[0][1]);
     for(q=1;q<pts.length;q++){hole.lineTo(pts[q][0],pts[q][1]);}
   }else{
     // 刀比圆弧半径还大（比如 Φ50 面铣刀），中心已经被削掉，按实心扇形处理
     if(pr<=0.80){for(q=0;q<=14;q++){psi=a0n+Math.PI*(1+sgn*q/14);pts.push(MM(rcmm*Math.cos(a0n)+toolRmm*Math.cos(psi),rcmm*Math.sin(a0n)+toolRmm*Math.sin(psi)));}}
     var nS2=Math.max(8,Math.min(150,Math.round(150*pr)));
     for(i=0;i<=nS2;i++){aa=a0n+(a1-a0n)*(i/nS2);pts.push(MM(RoMm*Math.cos(aa),RoMm*Math.sin(aa)));}
     for(q=0;q<=16;q++){t=a1+sgn*Math.PI*(q/16);pts.push(MM(rcmm*Math.cos(a1)+toolRmm*Math.cos(t),rcmm*Math.sin(a1)+toolRmm*Math.sin(t)));}
     hole.moveTo(0,0);
     for(q=0;q<pts.length;q++){hole.lineTo(pts[q][0],pts[q][1]);}
     hole.lineTo(0,0);
   }
   hole.closePath();sh.holes.push(hole);
   // 只用挤出体提供“外框侧壁 + 孔内壁”，它自带的前后盖一律不画（colorWrite/depthWrite 关掉），
   // 顶面另外用一张带孔的 ShapeGeometry 平片补上，坑里就不会再有多余的亮面
   var capInvisible=pocketGrp.userData.capInvisible;
   if(!capInvisible){capInvisible=new T.MeshBasicMaterial({colorWrite:false,depthWrite:false});pocketGrp.userData.capInvisible=capInvisible;}
   var wallM=pocketGrp.userData.wallM;
   if(!wallM){wallM=new T.MeshStandardMaterial({color:0x6a7d85,metalness:.34,roughness:.66,side:T.DoubleSide});pocketGrp.userData.wallM=wallM;}
   var geo=new T.ExtrudeGeometry(sh,{depth:dep,bevelEnabled:false,curveSegments:6});
   var rim=new T.Mesh(geo,[capInvisible,wallM]);rim.rotation.x=-Math.PI/2;rim.position.set(0,top-dep,CZ);
   pocketGrp.add(rim);pocketGrp.userData.rim=rim;
   var oldCore=pocketGrp.userData.core;
   if(oldCore){pocketGrp.remove(oldCore);pocketGrp.userData.core=null;}
   if(hasCore){
     var coreGeo=pocketGrp.userData.coreGeo;
     if(!coreGeo){coreGeo=new T.CylinderGeometry(1,1,1,64,1,false);pocketGrp.userData.coreGeo=coreGeo;}
     var coreM=pocketGrp.userData.coreM;
     if(!coreM){coreM=new T.MeshStandardMaterial({color:0x71858d,metalness:.52,roughness:.34});pocketGrp.userData.coreM=coreM;}
     var core=new T.Mesh(coreGeo,coreM);
     core.scale.set(Math.max(.02,Riw-.002),dep+.02,Math.max(.02,RiwZ-.002));
     core.position.set(0,top-dep/2+.006,CZ);
     pocketGrp.add(core);pocketGrp.userData.core=core;
   }
   var oldCap=pocketGrp.userData.capFace;
   if(oldCap){pocketGrp.remove(oldCap);try{oldCap.geometry.dispose();}catch(e){}}
   var capGeo=new T.ShapeGeometry(sh,8);capGeo.rotateX(-Math.PI/2);
   var capF=new T.Mesh(capGeo,stockMat);capF.position.set(0,top+.0018,CZ);
   pocketGrp.add(capF);pocketGrp.userData.capFace=capF;
   if(cutRing)cutRing.visible=false;
  }catch(e){window.__pkErr2=String(e&&e.message||e);}},
 clearPocket(){try{if(pocketGrp){(workpiece.parent||scene).remove(pocketGrp);pocketGrp=null;}workpiece.visible=true;}catch(e){}},resetCut(){if(cutRing)cutRing.visible=false;},focusCut(){
   // 切削特写：52° 广角、机位固定在罩门内侧，用投影偏移把工件推到面板留出的空档中心
   var bnd=cncPanelBand(canvas);
   var cw=Math.max(1,canvas.clientWidth),ch=Math.max(1,canvas.clientHeight);
   camera.fov=52;camera.clearViewOffset();
   var tanV=Math.tan(26*Math.PI/180);
   var tgt=new T.Vector3(0,2.78,-.10);
   var dir=new T.Vector3(.72,.40,.57).normalize();
   var d=1.96/Math.max(.30,bnd.fw)/(2*tanV*Math.max(.6,camera.aspect));
   d=Math.max(2.85,Math.min(4.30,d));
   camera.position.copy(tgt).addScaledVector(dir,d);
   controls.target.copy(tgt);
   controls.minDistance=1.4;controls.maxDistance=Math.max(24,d*8);
   camera.near=Math.max(.08,d*.02);camera.far=Math.max(80,d*10);
   camera.updateProjectionMatrix();camera.lookAt(controls.target);camera.updateMatrixWorld(true);
   var pc=new T.Vector3(0,2.62,-.10);
   cncApplyBand(camera,cw,ch,bnd.want,function(){var p=pc.clone().project(camera);return p.x;});
   controls.update();},pickAt(cx,cy){var rc=new T.Raycaster();var er=canvas.getBoundingClientRect();
  rc.setFromCamera(new T.Vector2(((cx-er.left)/er.width)*2-1,-(((cy-er.top)/er.height)*2-1)),camera);
  var hs=rc.intersectObjects(scene.children,true);var r=[];
  for(var i=0;i<Math.min(6,hs.length);i++){var h=hs[i];r.push({id:h.object.id,geo:h.object.geometry&&h.object.geometry.type,col:h.object.material&&h.object.material.color?h.object.material.color.getHexString():'-',par:h.object.parent&&h.object.parent.type,pk:!!(pocketGrp&&pocketGrp.children.indexOf(h.object)>=0),x:+h.point.x.toFixed(3),y:+h.point.y.toFixed(3),z:+h.point.z.toFixed(3)});}
  return r;},
dbg(){try{var o={},a=new T.Vector3();
  o.names=(function(){var n=[];scene.traverse(function(m){if(m.isMesh&&m.geometry&&m.geometry.type==='ExtrudeGeometry'){n.push([m.id,m.type,m.material&&m.material.color?m.material.color.getHexString():'-',m.parent&&m.parent.type]);}});return n;})();
  o.car=carriage.position.toArray().map(function(v){return +v.toFixed(3);});
  o.ys=ySaddle.position.toArray().map(function(v){return +v.toFixed(3);});
  zAxis.getWorldPosition(a);o.zaxis=a.toArray().map(function(v){return +v.toFixed(3);});
  workpiece.getWorldPosition(a);o.wp=a.toArray().map(function(v){return +v.toFixed(3);});
  if(toolTip){toolTip.getWorldPosition(a);o.tip=a.toArray().map(function(v){return +v.toFixed(4);});}
  try{var bb=new T.Box3();bb.expandByObject(toolBody);bb.expandByObject(toolTip);o.toolY=[+bb.min.y.toFixed(4),+bb.max.y.toFixed(4)];}catch(e){}
  o.zY=+zAxis.position.y.toFixed(4);
  if(pocketGrp){o.pk=pocketGrp.userData.pk;o.maxpk=pocketGrp.userData.maxpk;o.rimPts=(pocketGrp.userData.rim&&pocketGrp.userData.rim.geometry&&pocketGrp.userData.rim.geometry.attributes.position)?pocketGrp.userData.rim.geometry.attributes.position.count:0;}
  if(pocketGrp){var bb=new T.Box3().setFromObject(pocketGrp);var c=bb.getCenter(new T.Vector3());
    o.pkC=c.toArray().map(function(v){return +v.toFixed(3);});o.pkMin=bb.min.toArray().map(function(v){return +v.toFixed(3);});o.pkMax=bb.max.toArray().map(function(v){return +v.toFixed(3);});
    o.pkParent=pocketGrp.parent?pocketGrp.parent.type:'none';
    try{var eP=pocketGrp.userData.endP;if(eP){var eL=[-eP[0]*X_AXIS_SCALE,-eP[1]*Y_AXIS_SCALE];var tL=[-carriage.position.x,-ySaddle.position.z];o.pkChk={end:[+eL[0].toFixed(4),+eL[1].toFixed(4)],tool:[+tL[0].toFixed(4),+tL[1].toFixed(4)],d:+Math.hypot(eL[0]-tL[0],eL[1]-tL[1]).toFixed(4)};}}catch(e){}}
  return o;}catch(e){return String(e&&e.message||e);}},
guardBox(){const gb=new T.Box3().setFromObject(toolGuardGroup);return {min:gb.min.toArray().map(function(v){return +v.toFixed(2);}),max:gb.max.toArray().map(function(v){return +v.toFixed(2);}),cam:camera.position.toArray().map(function(v){return +v.toFixed(2);}),tgt:controls.target.toArray().map(function(v){return +v.toFixed(2);})};},
  probe(){const a=new T.Vector3(),b=new T.Vector3();toolTip.getWorldPosition(a);workpiece.getWorldPosition(b);return {tip:[+a.x.toFixed(3),+a.y.toFixed(3),+a.z.toFixed(3)],stock:[+b.x.toFixed(3),+b.y.toFixed(3),+b.z.toFixed(3)],ring:cutRing?[+cutRing.position.x.toFixed(3),+cutRing.position.z.toFixed(3),cutRing.visible,+cutRing.scale.x.toFixed(3)]:null,pocket:!!pocketGrp,wk:workpiece.visible};},setGhost(v){toolGuardGroup.traverse(function(o){if(!o.isMesh||!o.material||!o.material.color)return;var m=o.material;if(!m.userData.__org){m.userData.__org={t:m.transparent,o:m.opacity,d:m.depthWrite};}if(v){m.transparent=true;var cw=(m.color&&m.color.r>.45&&m.color.b<.62&&(m.color.r-m.color.b)>.10);m.opacity=cw?.02:.12;m.depthWrite=false;}else{var s=m.userData.__org;m.transparent=s.t;m.opacity=s.o;m.depthWrite=s.d;}});},setDoor(open){doorTarget=open?1:0;},isDoorOpen(){return doorTarget>.5;},pickDoor(nx,ny){const rc=new T.Raycaster();rc.setFromCamera(new T.Vector2(nx,ny),camera);return rc.intersectObjects([toolDoorLeft,toolDoorRight],true).length>0;},pickAny(nx,ny){const rc=new T.Raycaster();rc.setFromCamera(new T.Vector2(nx,ny),camera);const hit=rc.intersectObject(toolGuardGroup,true);return hit.length>0;},pickScreen(nx,ny){const rc=new T.Raycaster();rc.setFromCamera(new T.Vector2(nx,ny),camera);const hs=rc.intersectObject(toolGuardGroup,true);if(!hs.length){window.__pickDbg=null;return false;}const p=hs[0].point;window.__pickDbg=[+p.x.toFixed(2),+p.y.toFixed(2),+p.z.toFixed(2)];return (p.y>3.05);},setToolKind(kind){try{const g=kind||'flat';if(g==='ball'){toolBody.scale.set(.86,.86,.86);toolTip.geometry.dispose();toolTip.geometry=new T.SphereGeometry(.055,20,14);toolTip.position.set(0,2.735,.10);toolTip.rotation.z=0;}else if(g==='drill'){toolBody.scale.set(.78,.92,.78);toolTip.geometry.dispose();toolTip.geometry=new T.ConeGeometry(.05,.22,20);toolTip.position.set(0,2.66,.10);toolTip.rotation.z=Math.PI;}else if(g==='chamfer'){toolBody.scale.set(.95,.92,.95);toolTip.geometry.dispose();toolTip.geometry=new T.ConeGeometry(.085,.10,20);toolTip.position.set(0,2.71,.10);toolTip.rotation.z=Math.PI;}else if(g==='face'){toolBody.scale.set(3.4,.34,3.4);toolTip.geometry.dispose();toolTip.geometry=new T.CylinderGeometry(.20,.20,.06,28);toolTip.position.set(0,2.66,.10);toolTip.rotation.z=0;}else{toolBody.scale.set(1,1,1);toolTip.geometry.dispose();toolTip.geometry=new T.ConeGeometry(.056,.12,24);toolTip.position.set(0,2.70,.10);toolTip.rotation.z=Math.PI;}}catch(err){}},resize};
}
function blueMat(){return new T.MeshStandardMaterial({color:0x314b5b,metalness:.58,roughness:.31});}
window.initToolSetter3D=()=>{try{initToolSetter3D();if(tool3d)tool3d.startAnimation();}catch(e){console.error('tool 3D init failed',e);const s=document.getElementById('demoMachineState');if(s)s.textContent='3D LOAD ERROR';}};
window.stopToolSetter3D=()=>{if(tool3d)tool3d.stopAnimation();};
window.updateToolSetter3D=(x,y,z,phase,rpm)=>{if(tool3d){tool3d.setAxes(x,y);tool3d.setZ(z);tool3d.setPhase(phase);tool3d.setRPM(rpm);}};
window.updateCncMachinePose=(x,z,h,r)=>{if(tool3d)tool3d.setCncPose(x,z,h,r);};
window.toolSetDoor=(open)=>{if(tool3d)tool3d.setDoor(open);};
window.toolFitView=()=>{if(tool3d)tool3d.fitView();};
window.__cncCam=(px,py,pz,tx,ty,tz)=>{try{var t=tool3d;t.camera.position.set(px,py,pz);t.controls.target.set(tx,ty,tz);t.camera.lookAt(t.controls.target);t.controls.update();return 1;}catch(e){return String(e);}};
window.toolAxisLabels=(v)=>{if(tool3d&&tool3d.axisLabels)tool3d.axisLabels.visible=!!v;};
window.toolDoorIsOpen=()=>!!(tool3d&&tool3d.isDoorOpen());
window.toolSetCoolant=(v)=>{if(tool3d)tool3d.setCoolant(v);};
window.toolSetAlarm=(v)=>{try{setAlarmState(v);}catch(e){}};
window.toolPickDoor=(nx,ny)=>{return !!(tool3d&&tool3d.pickDoor(nx,ny));};
window.toolPickShell=(nx,ny)=>{return !!(tool3d&&tool3d.pickAny(nx,ny));};
window.toolPickScreen=(nx,ny)=>{return !!(tool3d&&tool3d.pickScreen(nx,ny));};
window.toolSetToolKind=(k)=>{
  var TR={flat:5,ball:4,chamfer:6,drill:2,face:25};
  window.__cncToolRmm=TR[k]!==undefined?TR[k]:5;
  try{if(tool3d&&tool3d.setToolKind)tool3d.setToolKind(k);}catch(e){}
};
window.__cncToolRmm=5;
window.toolSetGhost=(v)=>{try{if(window.__setCutaway)window.__setCutaway(!!v);}catch(e){}};
window.__cncProbe=()=>{try{return tool3d.probe();}catch(e){return String(e);}};
 window.__cncPick=(cx,cy)=>{try{var rc=new T.Raycaster();var er=canvas.getBoundingClientRect();
  rc.setFromCamera(new T.Vector2(((cx-er.left)/er.width)*2-1,-(((cy-er.top)/er.height)*2-1)),camera);
  var hs=rc.intersectObjects(scene.children,true);var r=[];for(var i=0;i<Math.min(4,hs.length);i++){var h=hs[i];r.push({d:+h.distance.toFixed(2),type:h.object.type,geo:h.object.geometry&&h.object.geometry.type,col:h.object.material&&h.object.material.color?h.object.material.color.getHexString():'-',p:h.object.parent&&h.object.parent.type,y:+h.point.y.toFixed(3),vis:h.object.visible});}
  return r;}catch(e){return String(e);}};
window.__cncPickAt=(x,y)=>{try{return tool3d.pickAt(x,y);}catch(e){return String(e);}};
window.__pkInfo=()=>{try{if(!pocketGrp)return 'none';return pocketGrp.children.map((c,i)=>i+':'+c.geometry.type+':'+(c.material&&c.material.color?c.material.color.getHexString():'arr')+':'+c.visible+'@'+c.position.y.toFixed(3)).join(' | ');}catch(e){return String(e);}};
window.__pkHide=(i,v)=>{try{if(!pocketGrp||!pocketGrp.children[i])return 'x';pocketGrp.children[i].visible=!!v;return pocketGrp.children[i].geometry.type+'->'+v;}catch(e){return String(e);}};
window.__cncDbg=()=>{try{return tool3d.dbg();}catch(e){return String(e);}};
 window.__cncGuardBox=()=>{try{return tool3d.guardBox();}catch(e){return String(e);}};
window.toolCutRing=(mx,my,rMM)=>{try{if(tool3d)tool3d.cutRingAt(mx,my,rMM);}catch(e){}};
window.toolResetCut=()=>{try{if(tool3d)tool3d.resetCut();}catch(e){}};
window.toolFocusCut=()=>{try{if(tool3d)tool3d.focusCut();}catch(e){}};
window.toolCarve=(p,a0,da,rMM,dMM)=>{try{if(tool3d&&tool3d.carvePocket)tool3d.carvePocket(p,a0,da,rMM,dMM);}catch(e){window.__pkErr=String(e&&e.message||e);}};
 window.toolPocket=(mx,my,rU,dMM)=>{try{if(tool3d&&tool3d.carvePocket)tool3d.carvePocket(1,0,Math.PI*2,rU,dMM);}catch(e){window.__pkErr=String(e&&e.message||e);}};
window.toolClearPocket=()=>{try{if(tool3d)tool3d.clearPocket();}catch(e){}};
window.updateCncWorkpiece=(c,hx,hz,force,mode=1,ringProgress=0,bossProgress=0)=>{if(tool3d)tool3d.setCncGeometry(c,hx,hz,!!force,mode,ringProgress,bossProgress);};
window.resetCncWorkpiece=()=>{if(tool3d)tool3d.resetCncGeometry();};
window.addEventListener('resize',()=>tool3d&&tool3d.resize());
</script>


<script>
function updateClock(){const d=new Date();document.getElementById('clock').textContent=d.toLocaleDateString('zh-CN')+' '+d.toLocaleTimeString('zh-CN',{hour12:false});document.getElementById('camTime').textContent='CAM-01　'+d.toLocaleTimeString('zh-CN',{hour12:false});}
updateClock();setInterval(updateClock,1000);
let alarmOn=false,patrolOn=false,taskNo=826;
let toolDemoRunning=false,toolBeepEnabled=false,toolAudioContext=null,toolDemoTimers=[];
function setToolSetterState(state,message){
  ['Green','Amber','Red'].forEach(name=>{
    const el=document.getElementById('signal'+name);
    if(el)el.classList.toggle('active',name.toLowerCase()===state);
  });
  const title=document.getElementById('toolStateTitle');
  const dot=document.getElementById('toolLiveDot');
  const event=document.getElementById('toolEvent');
  if(title)title.textContent=state==='green'?'正常运行 · 安全状态':state==='amber'?'预警 / 待处理':'故障报警 · 急停处理';
  if(dot)dot.style.background=state==='green'?'#45e0b1':state==='amber'?'#ffbd4d':'#ff5968';
  if(dot)dot.style.boxShadow='0 0 9px '+(state==='green'?'#45e0b1':state==='amber'?'#ffbd4d':'#ff5968');
  if(event){event.className='tool-event'+(state==='amber'?' warning':state==='red'?' triggered':'');event.textContent=message;}
  if(window.setToolTowerState)window.setToolTowerState(1,state);
}
function playToolBeep(){
  if(!toolBeepEnabled)return;
  try{
    const Ctx=window.AudioContext||window.webkitAudioContext;
    if(!Ctx)return;
    if(!toolAudioContext)toolAudioContext=new Ctx();
    if(toolAudioContext.state==='suspended')toolAudioContext.resume();
    [0,0.19].forEach(delay=>{
      const osc=toolAudioContext.createOscillator(),gain=toolAudioContext.createGain();
      osc.type='sine';osc.frequency.value=880;
      gain.gain.setValueAtTime(.0001,toolAudioContext.currentTime+delay);
      gain.gain.exponentialRampToValueAtTime(.10,toolAudioContext.currentTime+delay+.015);
      gain.gain.exponentialRampToValueAtTime(.0001,toolAudioContext.currentTime+delay+.12);
      osc.connect(gain);gain.connect(toolAudioContext.destination);
      osc.start(toolAudioContext.currentTime+delay);osc.stop(toolAudioContext.currentTime+delay+.13);
    });
  }catch(e){}
}
function toggleToolBeep(){
  toolBeepEnabled=!toolBeepEnabled;
  const btn=document.getElementById('toolBeepBtn');
  if(btn)btn.textContent=toolBeepEnabled?'♫ 蜂鸣开启':'♫ 蜂鸣关闭';
  if(toolBeepEnabled){
    try{const Ctx=window.AudioContext||window.webkitAudioContext;if(Ctx){toolAudioContext=toolAudioContext||new Ctx();toolAudioContext.resume();}}catch(e){}
    toast('对刀触发蜂鸣提示已开启');
  }else toast('蜂鸣提示已关闭');
}
function startStudentPracticalTraining(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='学生'){toast('该入口仅供学生账号使用');return;}
 if(!studentTaskActive){toast('等待老师下发实训任务，请老师先点击“实训任务下发”');return;}
 if(!window.openCncSim){toast('数控加工操作台尚未加载，请刷新页面后重试');return;}
 publishSharedRuntimeState({taskActive:true,taskId:studentTaskId,studentInCnc:true,studentStatus:'学生已进入数控加工实操台',systemState:'学生实操中',systemHint:'学生已进入数控加工操作台，正在进行实操'});
 window.openCncSim();
 setTimeout(function(){openStudentPracticalPanel();},180);
 toast('已进入数控加工实操台，请按教师下发的任务进行操作');
}
function openToolDemoPage(){
 // 数控加工 → 进入仿真操作台（左侧机床可点外壳，右侧真实 CNC 面板）
 if(window.openCncSim){
   window.openCncSim();
   const entry=document.getElementById('toolDemoEntryBtn');if(entry)entry.textContent='⚙ 数控加工';
   return;
 }
 const modal=document.getElementById('toolDemoModal');if(!modal)return;
 // 只打开工作台，不自动启动任何轴运动或加工循环。
 resetActiveToolSimulation();
 modal.classList.add('show');
 if(window.initToolSetter3D)window.initToolSetter3D();
 const entry=document.getElementById('toolDemoEntryBtn');if(entry)entry.textContent='⚙ 数控加工';
}
function closeToolDemo(e){
  if(e && e.target.id!=='toolDemoModal')return;
  const modal=document.getElementById('toolDemoModal');if(modal)modal.classList.remove('show');
  // 离开演示页面时，清理两个循环并停止渲染；保留 Three.js 场景供下次复用。
  resetActiveToolSimulation();
  if(window.stopToolSetter3D)window.stopToolSetter3D();
  if(toolAudioContext&&toolAudioContext.state!=='closed'){try{toolAudioContext.suspend();}catch(err){}}
}
let demoManualX=-12.438,demoManualY=3.216,demoManualZ=8.0,demoFeed=60;
function jogToolAxis(axis,delta){
 if(toolDemoRunning){toast('自动对刀运行中，请先复位后再手动点动');return;}
 const limits={x:[-80,80],y:[-60,60],z:[-2,30]};
 if(axis==='x')demoManualX=Math.max(limits.x[0],Math.min(limits.x[1],demoManualX+delta));
 else if(axis==='y')demoManualY=Math.max(limits.y[0],Math.min(limits.y[1],demoManualY+delta));
 else if(axis==='z')demoManualZ=Math.max(limits.z[0],Math.min(limits.z[1],demoManualZ+delta));
 const put=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
 put('demoReadoutX',demoManualX.toFixed(3));put('demoReadoutY',demoManualY.toFixed(3));put('demoReadoutZ',demoManualZ.toFixed(3));
 put('demoCoordX',demoManualX.toFixed(3));put('demoCoordY',demoManualY.toFixed(3));put('demoCoordZ',demoManualZ.toFixed(3));
 put('demoDistance',Math.max(0,demoManualZ).toFixed(2)+' mm');
 if(window.updateToolSetter3D)window.updateToolSetter3D(demoManualX,demoManualY,demoManualZ,demoManualZ<=0?'triggered':'approach',0);
 updateManualToolSignal();
 put('demoMachineState','JOG / '+axis.toUpperCase()+' AXIS');
 toast(axis.toUpperCase()+' 轴手动点动：'+(axis==='x'?demoManualX:axis==='y'?demoManualY:demoManualZ).toFixed(3)+' mm');
}
function updateManualToolSignal(){
 const signal=getToolProbeSignal(demoManualX,demoManualY,demoManualZ);
 const put=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
 const stage=signal.fault?3:signal.trigger?3:signal.state==='amber'?2:1;
 const title=signal.fault?'故障报警 · 红灯亮起':signal.trigger?'测头正常触发 · 橙灯待退刀':signal.state==='amber'?'临近预警 · 橙灯提醒':'正常运行 · 绿灯常亮';
 const caption=signal.fault?'红灯：检测到轴超程或错位碰撞风险，设备应急停止，排除故障后再复位。':signal.trigger?'橙灯：X/Y 对准测头中心，Z 到达测量面，触发坐标已锁存；向 Z+ 退刀。':signal.state==='amber'?'橙灯：进入 2.000 mm 安全预警范围，或 X/Y 尚未对准测头中心；请低速调整。':'绿灯：设备正常，X/Y 位置与 Z 安全距离均在允许范围。';
 put('demoStageTitle',title);
 put('demoStageStep','STAGE '+String(stage).padStart(2,'0')+' / 04');
 put('demoStageMessage',caption);
 put('demoReturnMessage',signal.reason+' X偏差 '+signal.dx.toFixed(3)+' mm，Y偏差 '+signal.dy.toFixed(3)+' mm。');
 put('demoReturnState',signal.fault?'故障急停 · '+signal.distance.toFixed(2)+' mm':signal.trigger?'正常触发 · 等待退刀':signal.state==='amber'?'预警 / 待处理 · '+signal.distance.toFixed(2)+' mm':'正常运行 · '+signal.distance.toFixed(2)+' mm');
 const bar=document.getElementById('demoDistanceBar');if(bar)bar.style.width=Math.max(0,Math.min(100,signal.distance/8*100))+'%';
 put('demoDistance',signal.distance.toFixed(2)+' mm');
 ['demoStep1','demoStep2','demoStep3','demoStep4'].forEach((id,i)=>{const el=document.getElementById(id);if(el)el.classList.toggle('active',i+1===stage);});
 setDemoLamp(signal.state);
 setToolSetterState(signal.state,signal.reason);
 if(signal.trigger&&!window._manualProbeTriggered){
  window._manualProbeTriggered=true;
  const cx=demoManualX.toFixed(3),cy=demoManualY.toFixed(3),cz=demoManualZ.toFixed(3);
  put('demoCoordX',cx);put('demoCoordY',cy);put('demoCoordZ',cz);
  put('demoOffset','触发 Z：'+cz+' mm');
  put('demoOffsetHint','触发坐标已记录；设置基准刀长后才能计算刀长补偿');
  const coord=document.getElementById('toolCoord'),offsetSmall=document.getElementById('toolOffset');
  if(coord)coord.textContent='X '+cx+'  Y '+cy+'  Z '+cz;
  if(offsetSmall)offsetSmall.textContent='触发 Z '+cz+' mm';
  const event=document.getElementById('toolEvent');
  if(event)event.textContent='['+new Date().toLocaleTimeString('zh-CN',{hour12:false})+'] 测头正常触发：X '+cx+' / Y '+cy+' / Z '+cz+'，坐标已锁存，等待退刀。';
  playToolBeep();
 }
 if(signal.fault)put('demoMachineState','ALARM / EMERGENCY STOP');
 else if(signal.trigger)put('demoMachineState','PROBE CONTACT / RETRACT');
 else put('demoMachineState','JOG / '+(signal.state==='amber'?'WARNING':'NORMAL'));
 if(window.updateToolSetter3D)window.updateToolSetter3D(demoManualX,demoManualY,demoManualZ,signal.fault?'fault':signal.trigger?'contact':signal.state==='amber'?'near':'approach',0);
}

function setDemoFeed(value){
  demoFeed=Number(value)||60;
  const label=document.getElementById('demoFeedValue');if(label)label.textContent=demoFeed+'%';
  const readout=document.getElementById('demoReadoutRPM');if(readout)readout.textContent=Math.round(1200*demoFeed/100);
}
function setDemoLamp(state){
  ['green','amber','red'].forEach(name=>{
    const el=document.getElementById('demoLamp'+name.charAt(0).toUpperCase()+name.slice(1));
    if(el)el.classList.toggle('active',name===state);
  });
}
function setDemoStage(stage,title,message,distance,step){
  const titleEl=document.getElementById('demoStageTitle');
  if(titleEl)titleEl.textContent=title;
  const stepEl=document.getElementById('demoStageStep');
  if(stepEl)stepEl.textContent='STAGE '+String(stage).padStart(2,'0')+' / 04';
  const msg=document.getElementById('demoStageMessage');
  if(msg)msg.textContent=message;
  const dist=document.getElementById('demoDistance');
  if(dist)dist.textContent=distance;
  const bar=document.getElementById('demoDistanceBar');
  if(bar)bar.style.width=(stage===1?'100%':stage===2?'48%':stage===3?'0%':'0%');
  const marker=document.getElementById('demoTravelMarker');
  if(marker)marker.style.transform='translate('+ (stage===1?'0':stage===2?'28px':stage===3?'65px':'65px') +',-3px)';
  [1,2,3,4].forEach(n=>{
    const el=document.getElementById('demoStep'+n);
    if(el)el.classList.toggle('active',n<=stage);
  });
  const glow=document.getElementById('demoContactGlow');
  if(glow)glow.classList.toggle('triggered',stage>=3);
  const note=document.getElementById('demoFooterNote');
  if(note)note.textContent=step;
  const spindle=document.getElementById('demoSpindle');
  if(spindle)spindle.style.top=(stage===1?'9%':stage===2?'11%':stage===3?'13%':'9%');
  const bit=document.getElementById('demoToolBit');
  if(bit)bit.style.height=(stage===1?'90px':stage===2?'112px':stage===3?'128px':'90px');
  const machine=document.getElementById('demoMachineState');
  if(machine)machine.textContent=(stage===3?'TRIGGERED':stage===4?'COMPLETE':'AUTO RUN');
  const rz=document.getElementById('demoReadoutZ');
  if(rz)rz.textContent=(stage===1?'8.000':stage===2?'0.800':stage===3?'0.000':'SAFE');
  const rpm=document.getElementById('demoReadoutRPM');
  if(rpm)rpm.textContent=(stage===1?'1200':stage===2?'450':stage===3?'0':'0');
}
let toolDemoElapsed=0,toolDemoLastTick=0,toolDemoPaused=false,toolDemoLoop=null;
const TOOL_PROBE_TARGET_X=-12.438;
const TOOL_PROBE_TARGET_Y=3.216;
const TOOL_PROBE_XY_TOLERANCE=0.5;
const TOOL_PROBE_WARN_DISTANCE=2.0;
function getToolProbeSignal(x,y,z){
 const dx=x-TOOL_PROBE_TARGET_X,dy=y-TOOL_PROBE_TARGET_Y;
 const xyAligned=Math.abs(dx)<=TOOL_PROBE_XY_TOLERANCE&&Math.abs(dy)<=TOOL_PROBE_XY_TOLERANCE;
 const travelFault=x< -80||x>80||y< -60||y>60||z< -0.001||z>30;
 if(travelFault)return {state:'red',fault:true,trigger:false,xyAligned,dx,dy,distance:Math.max(0,z),reason:'检测到轴超程或 Z 轴越过测头触发面，设备异常，立即停止并复位排查。'};
 if(z<=0.001){
  if(xyAligned)return {state:'amber',fault:false,trigger:true,xyAligned,dx,dy,distance:0,reason:'X/Y 已对准测头中心，Z 轴到达测量面，正常触发已锁存，等待 Z+ 退刀。'};
  return {state:'red',fault:true,trigger:false,xyAligned,dx,dy,distance:0,reason:'Z 轴已到测头表面，但 X/Y 未进入允许触发范围，判定为错位碰撞风险，立即停止。'};
 }
 if(z<=TOOL_PROBE_WARN_DISTANCE)return {state:'amber',fault:false,trigger:false,xyAligned,dx,dy,distance:z,reason:xyAligned?'刀尖进入测头临近区，需低速点动并注意观察。':'刀尖接近测头但 X/Y 尚未对准中心，请先调整位置，暂勿继续下降。'};
 return {state:'green',fault:false,trigger:false,xyAligned,dx,dy,distance:z,reason:'设备处于正常安全区，X/Y 偏差 '+Math.abs(dx).toFixed(3)+' / '+Math.abs(dy).toFixed(3)+' mm，Z 表面距离 '+z.toFixed(3)+' mm。'};
}
function updateToolDemoReadout(stage,x,y,z,dist,rpm){
 const put=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
 demoManualX=x;demoManualY=y;demoManualZ=z;
 put('demoReadoutX',x.toFixed(3));put('demoReadoutY',y.toFixed(3));put('demoReadoutZ',z.toFixed(3));put('demoReadoutRPM',String(rpm));
 put('demoCoordX',x.toFixed(3));put('demoCoordY',y.toFixed(3));put('demoCoordZ',z.toFixed(3));
 const signal=getToolProbeSignal(x,y,z),safeDist=signal.distance.toFixed(2)+' mm';
 put('demoDistance',safeDist);
 const bar=document.getElementById('demoDistanceBar');if(bar)bar.style.width=Math.max(0,Math.min(100,signal.distance/8*100))+'%';
 const returnState=document.getElementById('demoReturnState');
 const returnMessage=document.getElementById('demoReturnMessage');
 if(returnState)returnState.textContent=signal.fault?'故障急停 · '+safeDist:signal.trigger?'测头触发 · 待退刀':signal.state==='amber'?'预警 / 待处理 · '+safeDist:'正常运行 · 安全距离 '+safeDist;
 if(returnMessage)returnMessage.textContent=signal.reason+(signal.state==='amber'&&!signal.trigger?' X偏差 '+signal.dx.toFixed(3)+' mm，Y偏差 '+signal.dy.toFixed(3)+' mm。':'');
 setDemoLamp(signal.state);
 setToolSetterState(signal.state,signal.reason);
 if(signal.trigger){
  put('demoOffset','触发 Z：'+z.toFixed(3)+' mm');
  put('demoOffsetHint','触发坐标已记录；设置基准刀长后才能计算刀长补偿');
 }else if(signal.fault){
  put('demoOffset','故障锁定');
  put('demoOffsetHint','排除超程 / 错位碰撞后复位');
 }else if(!window._manualProbeTriggered){
  put('demoOffset','等待测头触发');
  put('demoOffsetHint','X/Y 对准中心，Z 进入 2.000 mm 预警区后切换橙灯');
 }
 if(window.updateToolSetter3D)window.updateToolSetter3D(x,y,z,signal.fault?'fault':signal.trigger?'contact':signal.state==='amber'?'near':'approach',rpm);
}

function setDemoStage(stage,title,message,distance,step){
 const titleEl=document.getElementById('demoStageTitle');if(titleEl)titleEl.textContent=title;
 const stepEl=document.getElementById('demoStageStep');if(stepEl)stepEl.textContent='STAGE '+String(stage).padStart(2,'0')+' / 04';
 const msg=document.getElementById('demoStageMessage');if(msg)msg.textContent=message;
 const dist=document.getElementById('demoDistance');if(dist)dist.textContent=distance;
 const bar=document.getElementById('demoDistanceBar');if(bar)bar.style.width=(stage===1?'100%':stage===2?'48%':stage===3?'0%':'0%');
 ['demoStep1','demoStep2','demoStep3','demoStep4'].forEach((id,i)=>{const e=document.getElementById(id);if(e)e.classList.toggle('active',i+1===stage);});
 const footer=document.getElementById('demoFooterNote');if(footer)footer.textContent=step;
 const machine=document.getElementById('demoMachineState');if(machine)machine.textContent=stage===3?'PROBE TRIGGERED':stage===4?'RETRACTING':'AUTO RUN';
}
function finishToolSetterDemo(){
 toolDemoRunning=false;toolDemoPaused=false;if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 const launch=document.getElementById('startProbeDemoBtn');if(launch){launch.disabled=false;launch.textContent='↻ 再次启动对刀演示';}
 const cncLaunch=document.getElementById('startCncProcessBtn');if(cncLaunch){cncLaunch.disabled=false;cncLaunch.textContent='⚙ 启动数控加工';}
 const cncTwo=document.getElementById('startCncCenterTwoBtn');if(cncTwo){cncTwo.disabled=false;cncTwo.textContent='⚙ 启动数控中心二';}
 
 const restart=document.getElementById('demoRestartBtn');if(restart){restart.disabled=false;restart.textContent='↻ 重新演示';}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=false;
}
function runToolDemoFrame(){
 if(!toolDemoRunning||toolDemoPaused)return;
 const now=performance.now(),dt=Math.min(.08,(now-toolDemoLastTick)/1000||0);toolDemoLastTick=now;
 toolDemoElapsed+=dt*(demoFeed/60);
 const t=toolDemoElapsed;
 let stage=1,z=8,dist=8,rpm=1200,x=-32.438,y=15.216,sub='X';
 // 46 秒完整流程：X 左右定位 -> Y 前后定位 -> Z 下降 -> 触发 -> 退刀。
 // 0-7s：只移动 X 轴，Y/Z 保持；7-14s：只移动 Y 轴，X/Z 保持。
 if(t<7){const p=t/7;x=-32.438+20*p;sub='X';}
 else if(t<14){x=-12.438;const p=(t-7)/7;y=15.216-12*p;sub='Y';}
 else{x=-12.438;y=3.216;}
 // 14-26s：X/Y 已定位，Z 轴从 8 mm 安全高度下降至 0.8 mm。
 if(t>=14&&t<26){const p=(t-14)/12;z=8-p*7.2;dist=z;sub='Z';}
 // 26-36s：橙灯区低速接近；36-40s：测头正常触发，橙灯保持并等待退刀。
 if(t>=26&&t<36){stage=2;const p=(t-26)/10;z=.8-p*.8;dist=Math.max(0,z);rpm=300;sub='Z';}
 if(t>=36&&t<40){stage=3;z=0;dist=0;rpm=0;sub='触发';}
 // 40-46s：Z 轴退回安全高度。
 if(t>=40&&t<46){stage=4;const p=(t-40)/6;z=8.0*p;dist=Math.max(0,z);rpm=0;sub='退刀';}
 if(t>=46){stage=4;z=8;dist=8;rpm=0;}
 updateToolDemoReadout(stage,x,y,z,dist,rpm);
 const stageText=[
  ['三轴定位 · '+(sub==='X'?'X 轴左右移动':sub==='Y'?'Y 轴前后移动':'Z 轴安全下降'),sub==='X'?'第一步：仅 X 轴工作台沿左右导轨移动，Y 轴和 Z 轴保持不动。':sub==='Y'?'第二步：X 轴已到位并保持，Y 轴鞍座沿前后导轨移动。':'第三步：X/Y 定位完成，Z 轴主轴滑枕从安全高度缓慢下降。','绿灯：三轴定位阶段，按 X、Y、Z 顺序逐轴运动，刀尖尚未触碰对刀面。'],
  ['Z 轴临近对刀点 · 橙灯提醒','X/Y 轴保持定位，Z 轴主轴滑枕低速缓慢进给，逐步接近对刀仪测量面。','橙灯：进入临近触发区，低速进给，请观察刀尖与测量面的距离变化。'],
  ['测头正常触发 · 橙灯待退刀','X/Y 已对准测头中心，Z 到达测量面，触发坐标锁存，主轴停止并准备退刀。','橙灯：正常测头触发属于流程事件，不是设备故障；坐标已锁存，等待 Z+ 退刀。'],
  ['退回安全位 · 结果确认','Z 轴正在缓慢回升至安全高度；测量坐标与刀长补偿值已生成，等待退刀完成。','退刀中：Z 轴回到安全高度后，本次自动对刀流程完成。']
 ];
 const prev=window._toolDemoStage||0,prevSub=window._toolDemoSubstage||'';
 if(stage!==prev||sub!==prevSub){
  window._toolDemoStage=stage;window._toolDemoSubstage=sub;
  // Signal lamps are driven only by getToolProbeSignal() in updateToolDemoReadout().
  // The process stage and the physical safety state are separate; never overwrite the live signal here.
  setDemoStage(stage,stageText[stage-1][0],stageText[stage-1][1],stage===4?'退刀中 · '+dist.toFixed(2)+' mm':dist.toFixed(2)+' mm',stageText[stage-1][2]);
 }
 if(stage===3&&prev!==3){
  const cx=x.toFixed(3),cy=y.toFixed(3),cz=z.toFixed(3);
  const coord=document.getElementById('toolCoord'),offsetSmall=document.getElementById('toolOffset');
  if(coord)coord.textContent='X '+cx+'  Y '+cy+'  Z '+cz;
  if(offsetSmall)offsetSmall.textContent='触发 Z '+cz+' mm';
  ['demoCoordX','demoCoordY','demoCoordZ'].forEach((id,i)=>{const e=document.getElementById(id);if(e)e.textContent=[cx,cy,cz][i];});
  const off=document.getElementById('demoOffset');if(off)off.textContent='触发 Z：'+cz+' mm';
  const oh=document.getElementById('demoOffsetHint');if(oh)oh.textContent='触发坐标已锁存；设置基准刀长后才能计算补偿';
  const event=document.getElementById('toolEvent');if(event)event.textContent='['+new Date().toLocaleTimeString('zh-CN',{hour12:false})+'] 测头正常触发：X '+cx+' / Y '+cy+' / Z '+cz+'，坐标已锁存。';
  window._manualProbeTriggered=true;
  playToolBeep();
 }
 if(t>=46&&prev!==5){window._toolDemoStage=5;finishToolSetterDemo();const machine=document.getElementById('demoMachineState');if(machine)machine.textContent='CYCLE COMPLETE';}
}
function startToolSetterDemo(){
 if(cncLoop){toast('请先停止数控加工，再启动对刀演示');return;}
 if(window.cncMode)resetCncMachining();
 if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 toolDemoRunning=true;toolDemoPaused=false;toolDemoElapsed=0;toolDemoLastTick=performance.now();window._toolDemoStage=0;window._manualProbeTriggered=false;
 const modal=document.getElementById('toolDemoModal');if(modal)modal.classList.add('show');
 if(window.initToolSetter3D)window.initToolSetter3D();
 const launch=document.getElementById('startProbeDemoBtn');if(launch){launch.disabled=true;launch.textContent='⏳ 对刀演示中';}
 const cncLaunch=document.getElementById('startCncProcessBtn');if(cncLaunch)cncLaunch.disabled=true;
 const cncTwo=document.getElementById('startCncCenterTwoBtn');if(cncTwo)cncTwo.disabled=true;
 
 const restart=document.getElementById('demoRestartBtn');if(restart){restart.disabled=true;restart.textContent='⏳ 演示进行中';}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=true;
 ['demoCoordX','demoCoordY','demoCoordZ'].forEach(id=>{const e=document.getElementById(id);if(e)e.textContent='等待触发';});
 const off=document.getElementById('demoOffset');if(off)off.textContent='等待红灯触发';
 const oh=document.getElementById('demoOffsetHint');if(oh)oh.textContent='触发后自动锁存坐标并计算';
 setDemoLamp('green');setToolSetterState('green','绿灯：刀尖正在靠近对刀面，保持安全距离。');
 setDemoStage(1,'安全接近区间 · 绿灯常亮','仿真机床已启动，主轴与 Z 轴进入自动对刀准备。','8.00 mm','演示数据为模拟值，运动轨迹用于教学展示。');
 demoManualX=-32.438;demoManualY=15.216;demoManualZ=8;updateToolDemoReadout(1,demoManualX,demoManualY,8,8,1200);
 toolDemoLoop=setInterval(runToolDemoFrame,40);
}
function pauseToolSetterDemo(){
 if(window.cncMode){pauseCncMachining();return;}
 if(!toolDemoRunning){toast('请先启动对刀演示');return;}
 toolDemoPaused=!toolDemoPaused;toolDemoLastTick=performance.now();
 const btn=document.getElementById('demoPauseBtn');if(btn)btn.textContent=toolDemoPaused?'▶ 继续':'Ⅱ 暂停';
 const state=document.getElementById('demoMachineState');if(state)state.textContent=toolDemoPaused?'CYCLE PAUSED':'AUTO RUN';
 toast(toolDemoPaused?'仿真已暂停':'仿真继续运行');
}
function resetToolSetterDemo(){
 if(window.cncMode){resetCncMachining();return;}
 if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 toolDemoRunning=false;toolDemoPaused=false;toolDemoElapsed=0;window._toolDemoStage=0;window._toolDemoSubstage='';window._manualProbeTriggered=false;
 const launch=document.getElementById('startProbeDemoBtn');if(launch){launch.disabled=false;launch.textContent='▶ 启动对刀演示';}
 const cncLaunch=document.getElementById('startCncProcessBtn');if(cncLaunch){cncLaunch.disabled=false;cncLaunch.textContent='⚙ 启动数控加工';}
 const cncTwo=document.getElementById('startCncCenterTwoBtn');if(cncTwo){cncTwo.disabled=false;cncTwo.textContent='⚙ 启动数控中心二';}
 
 const restart=document.getElementById('demoRestartBtn');if(restart){restart.disabled=false;restart.textContent='↺ 复位当前演示';restart.onclick=resetActiveToolSimulation;}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=true;
 setDemoLamp('green');setDemoStage(1,'准备就绪 · 等待启动','机床处于安全待机状态，可开始自动对刀。','8.00 mm','演示数据为模拟值，用于展示对刀流程。');
 demoManualX=-12.438;demoManualY=3.216;demoManualZ=8;updateToolDemoReadout(1,demoManualX,demoManualY,8,8,0);setToolSetterState('green','绿灯：刀尖位于安全接近位置，等待启动。');
 const machine=document.getElementById('demoMachineState');if(machine)machine.textContent='READY';
}


/* CNC machining simulation with progressive solid-geometry material removal. */
let cncLoop=null,cncTime=0,cncTick=0,cncPaused=false,cncFinished=false,cncVariant=1;
window.cncMode=false;
function cncText(id,v){const e=document.getElementById(id);if(e)e.textContent=v;}
function cncRoundedPath(w,h,r,n=10){const a=w/2,b=h/2,c=[[a-r,-b+r,-Math.PI/2,0],[a-r,b-r,0,Math.PI/2],[-a+r,b-r,Math.PI/2,Math.PI],[-a+r,-b+r,Math.PI,Math.PI*1.5]],p=[];c.forEach(([x,z,s,e])=>{for(let i=0;i<=n;i++){const t=s+(e-s)*i/n;p.push([x+Math.cos(t)*r,z+Math.sin(t)*r]);}});return p;}
function startCncMachining(mode=1){
 if(cncLoop){toast('数控加工正在运行');return;}if(false){toast('请先点击“物件放取”放置毛坯');return;}if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}toolDemoRunning=false;toolDemoPaused=false;
 window.cncMode=true;cncVariant=mode===2?2:1;cncPaused=false;cncFinished=false;cncTime=0;cncTick=performance.now();
 const m=document.getElementById('toolDemoModal');if(m)m.classList.add('show');if(window.initToolSetter3D)window.initToolSetter3D();
 const p=document.getElementById('cncProgressPanel');if(p)p.hidden=false;
 const b=document.getElementById('startCncProcessBtn');if(b){b.disabled=true;b.textContent=cncVariant===2?'⏳ 数控中心二运行中':'⏳ 数控加工中';}
 const b2=document.getElementById('startCncCenterTwoBtn');if(b2){b2.disabled=true;b2.textContent='⏳ 数控中心二运行中';}
 
 const probeBtn=document.getElementById('startProbeDemoBtn');if(probeBtn){probeBtn.disabled=true;probeBtn.textContent='▶ 启动对刀演示';}
 const r=document.getElementById('demoRestartBtn');if(r){r.disabled=true;r.textContent='⏳ 加工进行中';r.onclick=()=>startCncMachining(cncVariant);}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停加工';
 const report=document.getElementById('demoReport');if(report)report.hidden=true;
 if(window.updateCncWorkpiece)window.updateCncWorkpiece(.002,0,0,true,cncVariant,0,0);if(window.updateCncMachinePose)window.updateCncMachinePose(-.88,-.48,.18,0);
 const stepNames=cncVariant===2?['外轮廓圆角铣削','内环逆时针走刀','中心凸台保留','成型确认']:['外轮廓铣削','中心定位与下刀','中心通孔加工','成型确认'];stepNames.forEach((v,i)=>{const e=document.querySelector('#demoStep'+(i+1)+' span');if(e)e.textContent=v;});
 cncText('demoStageTitle','外轮廓粗铣 · 刀路启动');cncText('demoStageStep','STAGE 01 / 04');cncText('demoStageMessage','主轴启动，立铣刀沿毛坯外侧闭合轮廓走刀，工件四角开始逐步去料。');
 cncText('demoReturnState','加工中 · 外轮廓铣削');cncText('demoReturnMessage','刀具沿工件外周走刀；三维工件实体将随切削进度改变。');
 cncText('cncProcessTitle',cncVariant===2?'数控中心二 · 外轮廓加工':'外轮廓粗铣');cncText('cncProcessDetail',cncVariant===2?'第一道工序：先加工圆角矩形外轮廓，随后沿内侧逆时针铣削并保留中心凸台。':'第 1 道工序：沿圆角矩形闭合轨迹铣削外轮廓。');
 setDemoLamp('amber');setToolSetterState('amber','数控加工运行：主轴旋转，刀具沿预设外轮廓刀路进给。');
 cncLoop=setInterval(runCncMachiningFrame,40);toast('数控加工启动：外轮廓铣削');
}
function runCncMachiningFrame(){
 if(!cncLoop||cncPaused)return;
 const now=performance.now(),dt=Math.min(.08,(now-cncTick)/1000||0);cncTick=now;cncTime+=dt*(demoFeed/60);
 const t=cncTime,total=60,mode=cncVariant;
 let stage=1,x=0,z=0,h=.18,rpm=2400,c=.242,hx=0,hz=0,ring=0,boss=0,title='',msg='',detail=''; // Keep the completed outer radius during tool retract/transfer; early cutting overwrites c progressively.
 if(t<22){
  const q=t/22;c=.02+q*.222;
  const path=cncRoundedPath(1.64,.80,.30),v=q*path.length*2,i=Math.floor(v)%path.length,f=v%1,a=path[i],b=path[(i+1)%path.length];
  x=a[0]+(b[0]-a[0])*f;z=a[1]+(b[1]-a[1])*f;h=-.38;
  title='外轮廓铣削 · 圆角轮廓生成';msg='刀具沿毛坯外侧闭合轨迹运动，逐步加工四边和圆角。两个加工模式均先完成这道外轮廓工序。';detail='外轮廓走刀 '+Math.round(q*100)+'%；正在加工四边及圆角过渡段。';
 }else if(t<28){
  stage=1;const q=(t-22)/6,start=cncRoundedPath(1.64,.80,.30)[0],dest=mode===2?cncRoundedPath(1.18,.56,.17)[0]:[0,0];
  if(q<.45){const lift=q/.45;x=start[0];z=start[1];h=-.38+(.18+.38)*lift;title='外轮廓完成 · 刀具抬升至安全高度';msg='外轮廓圆角加工完成，刀具先垂直抬升并完全离开工件，确保安全间隙后才进行水平移动。';detail='安全退刀 '+Math.round(lift*100)+'%；刀具尚未横向移动。';}
  else{const travel=(q-.45)/.55;x=start[0]+(dest[0]-start[0])*travel;z=start[1]+(dest[1]-start[1])*travel;h=.18;title=mode===2?'安全高度移动 · 对准内环起刀点':'安全高度移动 · 对准工件中心';msg=mode===2?'刀具保持安全高度，移动到工件内环起刀位置；准备沿轮廓逆时针向内铣削。':'刀具保持安全高度，移动到工件正中心上方；尚未下刀，因此中心孔不会提前出现。';detail='安全定位 '+Math.round(travel*100)+'%；刀尖始终保持在毛坯上方。';}
 }else if(t<32){
  stage=2;const q=(t-28)/4;
  if(mode===2){const p=cncRoundedPath(1.18,.56,.17)[0];x=p[0];z=p[1];}else{x=0;z=0;}
  h=.18-.56*q;rpm=mode===2?2000:2200;
  title=mode===2?'内环起刀定位 · 刀具缓慢下降':'中心定位完成 · 刀具向下接近工件';
  msg=mode===2?'刀具已到达内环起刀点上方，正在缓慢下降至切削高度；中心凸台区域暂不切削。':'刀具已准确位于工件正中心上方，现在缓慢下降。刀具接触工件之前不生成孔洞。';
  detail='Z 轴下刀 '+Math.round(q*100)+'%；当前只执行进刀，尚未形成可见孔洞或内腔。';
 }else if(mode===1&&t<52){
  stage=2;
  const q=(t-32)/20,passes=3,lap=q*passes,pass=Math.min(passes-1,Math.floor(lap)),u=lap-pass;
  // The cutter follows an expanding elliptical spiral: each full revolution tracks the oval
  // contour at a slightly larger offset, so the opening grows gradually from a pilot cut.
  const rx=.018+.297*q,rz=.014+.211*q,ang=lap*Math.PI*2;
  c=.242;hx=Math.min(.315,rx);hz=Math.min(.225,rz);
  x=rx*Math.cos(ang);z=rz*Math.sin(ang);h=-.53;rpm=3200;
  title='椭圆孔轮廓铣削 · 分层扩孔';
  msg='刀具沿椭圆孔边界连续走刀：每完成一圈后按预设偏置向外扩展，逐层去除内部材料。孔洞只随实际走刀进度扩大，保持椭圆轮廓。';
  detail='椭圆轮廓第 '+(pass+1)+' / '+passes+' 圈 · 当前圈 '+Math.round(u*100)+'%；孔半轴逐步扩展至设计尺寸。';
 }else if(mode===1&&t<56){
  stage=3;const q=(t-52)/4,ang=q*Math.PI*2;
  c=.242;hx=.315;hz=.225;x=.315*Math.cos(ang);z=.225*Math.sin(ang);h=-.53;rpm=2800;
  title='椭圆通孔 · 内壁精加工';
  msg='刀具沿最终椭圆孔内壁完整走完一圈，修整孔壁与边缘过渡；椭圆孔保持设计长短轴比例，不改成圆孔。';
  detail='椭圆孔精加工 '+Math.round(q*100)+'%；刀尖沿椭圆内壁闭合轨迹运行。';
 }else if(mode===2&&t<54){
  stage=2;const q=(t-32)/22,phase=(q*5)%1,w=1.18-.56*q,d=.56-.28*q,r=.17-.065*q,path=cncRoundedPath(w,d,r,18);
  const v=phase*path.length,i=Math.floor(v)%path.length,f=v%1,a=path[i],b=path[(i+1)%path.length];
  x=a[0]+(b[0]-a[0])*f;z=a[1]+(b[1]-a[1])*f;h=-.38-.10*q;rpm=3000;c=.242;ring=q;boss=Math.min(1,q*1.35);
  title='数控中心二 · 逆时针向内轮廓铣削';msg='刀具沿圆角矩形内侧轮廓逆时针连续走刀，并逐圈向中心收拢。只去除中心凸台周围的材料，中心区域保留不切穿。';detail='内环逆时针铣削 '+Math.round(q*100)+'%；环形加工区域逐渐扩展，中心凸台保留并显现。';
 }else if(mode===2&&t<58){
  stage=3;const q=(t-54)/4,ang=q*Math.PI*8;x=Math.cos(ang)*.30;z=Math.sin(ang)*.15;h=-.48;rpm=2400;c=.242;ring=1;boss=1;
  title='中心凸台与环形台阶 · 精加工';msg='刀具沿中心凸台外围进行最后一圈逆时针精修，保留中间完整凸起，不加工通孔。';detail='中心凸台精修 '+Math.round(q*100)+'%；环形台阶完成，中心保留实体。';
 }else{
  stage=4;c=.242;h=.18;rpm=0;
  if(mode===1){hx=.315;hz=.225;title='加工完成 · 中心通孔成型';msg='圆角外轮廓和中心贯穿孔加工完成，刀具已抬升至安全高度。';detail='最终零件：圆角外轮廓 + 中心通孔。';}
  else{ring=1;boss=1;title='加工完成 · 中心凸台保留';msg='外轮廓圆角及内环逆时针铣削完成，中心凸台完整保留，刀具已安全退回。';detail='最终零件：圆角外轮廓 + 环形铣削台阶 + 中心凸台。';}
 }
 if(window.updateCncWorkpiece)window.updateCncWorkpiece(c,hx,hz,false,mode,ring,boss);
 if(window.updateCncMachinePose)window.updateCncMachinePose(x,z,h,rpm);
 const pct=Math.round(Math.min(1,t/total)*100),bar=document.getElementById('cncProgressBar');if(bar)bar.style.width=pct+'%';cncText('cncPercent',pct+'%');
 [['demoReadoutX',x],['demoReadoutY',z],['demoReadoutZ',h],['demoCoordX',x],['demoCoordY',z],['demoCoordZ',h]].forEach(([id,v])=>cncText(id,v.toFixed(3)));
 cncText('demoReadoutRPM',rpm);cncText('demoOffset',stage===4?'加工完成':'切削深度 '+Math.max(0,-h).toFixed(3)+' mm');
 cncText('demoOffsetHint',mode===2?'环形铣削 · 中心凸台保留':stage===4?'外轮廓圆角 + 中心贯穿孔':'主轴 '+rpm+' rpm · 刀具按预设轨迹进给');
 cncText('demoStageTitle',title);cncText('demoStageStep',t>=22&&t<28?'SAFE TRANSFER':('STAGE '+String(stage).padStart(2,'0')+' / 04'));
 cncText('demoStageMessage',msg);cncText('demoReturnState',t>=22&&t<28?'安全抬刀 · 移动至加工位置':(stage===4?'安全退刀 · 加工完成':'加工中 · '+(mode===2?'环形逆时针铣削':'中心区域切削')));
 cncText('demoReturnMessage',detail);cncText('cncProcessTitle',title);cncText('cncProcessDetail',detail);
 cncText('demoMachineState',stage===4?'CNC COMPLETE':(t>=22&&t<28?'SAFE TRANSFER':'CNC MILLING · S'+stage));
 ['demoStep1','demoStep2','demoStep3','demoStep4'].forEach((id,i)=>{const e=document.getElementById(id);if(e)e.classList.toggle('active',i+1===stage);});
 setDemoLamp(stage===4?'green':'amber');setToolSetterState(stage===4?'green':'amber',msg);
 if(t>=total&&!cncFinished){cncFinished=true;finishCncMachining();}
}
function finishCncMachining(){
 if(cncLoop){clearInterval(cncLoop);cncLoop=null;}
 const b=document.getElementById('startCncProcessBtn');if(b){b.disabled=false;b.textContent=cncVariant===1?'↻ 再次数控加工':'⚙ 启动数控加工';}
 const b2=document.getElementById('startCncCenterTwoBtn');if(b2){b2.disabled=false;b2.textContent=cncVariant===2?'↻ 再次数控中心二':'⚙ 启动数控中心二';}
 
 const probeBtn=document.getElementById('startProbeDemoBtn');if(probeBtn){probeBtn.disabled=false;probeBtn.textContent='▶ 启动对刀演示';}
 const r=document.getElementById('demoRestartBtn');if(r){r.disabled=false;r.textContent=cncVariant===2?'↻ 重新运行数控中心二':'↻ 重新加工';r.onclick=()=>startCncMachining(cncVariant);}
 const report=document.getElementById('demoReport'),summary=cncVariant===2?'外轮廓圆角加工完成 · 内环逆时针铣削完成 · 中心凸台保留':'外轮廓圆角加工完成 · 中心通孔已贯穿 · 刀具已退回安全高度';
 if(report){report.hidden=false;const b3=report.querySelector('b'),sp=report.querySelector('span');if(b3)b3.textContent=cncVariant===2?'✓ 数控中心二加工完成 · 中心凸台已保留':'✓ 数控加工完成 · 成型零件已生成';if(sp)sp.textContent=summary;}
 cncText('demoFooterNote',cncVariant===2?'加工完成 · 圆角外轮廓、环形台阶及中心凸台已成型':'加工完成 · 工件已形成圆角外轮廓与中心通孔');
 toast(cncVariant===2?'数控中心二完成：中心凸台已保留':'数控加工完成：圆角外轮廓与中心通孔已成型');
}
function pauseCncMachining(){if(!cncLoop){toast('请先启动数控加工');return;}cncPaused=!cncPaused;cncTick=performance.now();const b=document.getElementById('demoPauseBtn');if(b)b.textContent=cncPaused?'▶ 继续加工':'Ⅱ 暂停加工';cncText('demoMachineState',cncPaused?'CNC PAUSED':'CNC MILLING');toast(cncPaused?'数控加工已暂停':'数控加工继续运行');}
function resetActiveToolSimulation(){
 if(cncLoop||window.cncMode||cncFinished)resetCncMachining();
 resetToolSetterDemo();
 const probe=document.getElementById('startProbeDemoBtn');if(probe){probe.disabled=false;probe.textContent='▶ 启动对刀演示';}
 const cnc=document.getElementById('startCncProcessBtn');if(cnc){cnc.disabled=false;cnc.textContent='⚙ 启动数控加工';}
 const cnc2=document.getElementById('startCncCenterTwoBtn');if(cnc2){cnc2.disabled=false;cnc2.textContent='⚙ 启动数控中心二';}
 
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
}
function resetCncMachining(){
 if(cncLoop){clearInterval(cncLoop);cncLoop=null;}window.cncMode=false;cncPaused=false;cncFinished=false;cncTime=0;cncVariant=1;
 if(window.resetCncWorkpiece)window.resetCncWorkpiece();if(window.updateCncMachinePose)window.updateCncMachinePose(0,0,.18,0);
 const p=document.getElementById('cncProgressPanel');if(p)p.hidden=true;const b=document.getElementById('startCncProcessBtn');if(b){b.disabled=false;b.textContent='⚙ 启动数控加工';}
 const b2=document.getElementById('startCncCenterTwoBtn');if(b2){b2.disabled=false;b2.textContent='⚙ 启动数控中心二';}
 
 const probeBtn=document.getElementById('startProbeDemoBtn');if(probeBtn){probeBtn.disabled=false;probeBtn.textContent='▶ 启动对刀演示';}
 const r=document.getElementById('demoRestartBtn');if(r){r.disabled=false;r.textContent='↺ 复位当前演示';r.onclick=resetActiveToolSimulation;}const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=true;
 ['安全接近','临近提醒','触发采样','结果确认'].forEach((v,i)=>{const e=document.querySelector('#demoStep'+(i+1)+' span');if(e)e.textContent=v;});
 cncText('demoStageTitle','准备就绪 · 等待启动');cncText('demoStageStep','STAGE 01 / 04');cncText('demoStageMessage','刀尖位于安全接近区间，尚未接触对刀面。');cncText('demoMachineState','READY');cncText('cncPercent','0%');cncText('cncProcessTitle','数控加工准备');cncText('cncProcessDetail','等待启动加工循环。');cncText('demoFooterNote','演示数据为模拟值，用于展示对刀流程.');
 setDemoLamp('green');setToolSetterState('green','绿灯：刀尖位于安全接近位置，等待启动。');
}

function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.classList.add('show');clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>t.classList.remove('show'),1900);}
const device04ReadyStorageKey='dt_device04_check_passed_v1';
let device04Ready=false;
try{device04Ready=localStorage.getItem(device04ReadyStorageKey)==='true';}catch(e){}
let device04Checking=false,device04Timer=null;
function toggleEquipmentList(){
  const list=document.getElementById('equipmentList');
  const toggle=document.getElementById('equipmentToggle');
  const expanded=toggle.getAttribute('aria-expanded')==='true';
  toggle.setAttribute('aria-expanded',String(!expanded));
  list.hidden=expanded;
  document.getElementById('equipmentCaret').textContent=expanded?'⌄':'⌃';
  if(!expanded)toast('已展开实训设备列表');
}
document.getElementById('equipmentToggle').addEventListener('keydown',function(e){
  if(e.key==='Enter'||e.key===' '){e.preventDefault();toggleEquipmentList();}
});
function openDeviceModal(title,body){
  document.getElementById('modalTitle').textContent=title;
  document.getElementById('modalBody').innerHTML=body;
  document.getElementById('modalMask').classList.add('show');
}
function updateEquipmentCounters(){
  const rows=[...document.querySelectorAll('#equipmentList .device')];
  const online=rows.filter(x=>x.classList.contains('running')).length;
  const ready=rows.filter(x=>x.classList.contains('ready')).length;
  const total=rows.length;
  const set=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=String(value).padStart(2,'0');};
  const inspecting=rows.filter(x=>x.classList.contains('inspect')).length;
  set('deviceTotal',total);set('onlineCount',online);set('readyCount',ready);set('inspectCount',inspecting);
  set('bottomDeviceTotal',total);set('bottomOnlineCount',online);
}
let applyingSharedDeviceState=false;
const classroomSyncKey='dt_classroom_shared_state_v1';
const classroomDeviceSyncKey=classroomSyncKey+'_devices';
const classroomStudentSyncKey=classroomSyncKey+'_students';
const classroomRuntimeSyncKey=classroomSyncKey+'_runtime';
let classroomChannel=null;
try{if('BroadcastChannel' in window)classroomChannel=new BroadcastChannel('dt-classroom-sync-v1');}catch(e){}
function publishSharedDeviceStates(){
 if(applyingSharedDeviceState)return;
 const states=[...document.querySelectorAll('#equipmentList .device')].map(el=>({id:el.dataset.device,state:el.classList.contains('running')?'running':el.classList.contains('inspect')?'inspect':'ready'}));
 const payload={type:'devices',states:states,at:Date.now()};
 try{localStorage.setItem(classroomDeviceSyncKey,JSON.stringify(payload));}catch(e){}
 if(classroomChannel)try{classroomChannel.postMessage({type:'devices',states:states,at:Date.now()});}catch(e){}
}
function applySharedDeviceStates(states){
 if(!Array.isArray(states))return;
 applyingSharedDeviceState=true;
 states.forEach(item=>{
  const el=document.querySelector('#equipmentList .device[data-device="'+String(item.id).replace(/[^0-9]/g,'')+'"]');
  if(!el)return;
  const state=['running','ready','inspect'].includes(item.state)?item.state:'ready';
  setDeviceState(el,state,state==='running'?'运行中':state==='inspect'?'待检查':'正常·待运行');
 });
 applyingSharedDeviceState=false;
}
function resetDevicesToOriginalState(){
 // 教师重新进入平台时恢复演示初始状态：04号机床必须重新待检查，不能沿用上一次浏览器缓存的已通过状态。
 device04Ready=false;
 try{localStorage.setItem(device04ReadyStorageKey,'false');}catch(e){}
 const original=[
  {id:'1',state:'running',label:'运行中'},
  {id:'2',state:'running',label:'运行中'},
  {id:'3',state:'ready',label:'正常·待运行'},
  {id:'4',state:'inspect',label:'待检查'},
  {id:'5',state:'ready',label:'正常·待运行'},
  {id:'6',state:'ready',label:'正常·待运行'},
  {id:'7',state:'ready',label:'正常·待运行'}
 ];
 applyingSharedDeviceState=true;
 original.forEach(item=>{
  const el=document.querySelector('#equipmentList .device[data-device="'+item.id+'"]');
  if(el)setDeviceState(el,item.state,item.label);
 });
 applyingSharedDeviceState=false;
 publishSharedDeviceStates();
}
function setDeviceState(device,state,label){
  if(!device)return;
  device.classList.remove('running','ready','inspect','starting');
  device.classList.add(state);
  const dot=device.querySelector('.dot');
  const badge=device.querySelector('.status');
  if(dot)dot.className='dot'+(state==='inspect'?' warn':state==='ready'?' ready':'');
  if(badge){
    badge.className='status'+(state==='inspect'?' warn':state==='ready'?' ready':'');
    badge.textContent=label;
  }
  updateEquipmentCounters();
  if(!applyingSharedDeviceState)publishSharedDeviceStates();
setToolSetterState('green','绿灯：刀尖靠近但未触碰对刀面，处于安全接近区间。');
}
function updateDevice04Ready(){
  device04Ready=true;
  try{localStorage.setItem(device04ReadyStorageKey,'true');}catch(e){}
  const device=document.getElementById('device04');
  if(!device)return;
  setDeviceState(device,'ready','正常·待运行');
}
function showDevice04Result(){
  openDeviceModal('HPY-RS03 实训台 04 · 检测报告',
    '<div class="diagnostic-box"><div class="diagnostic-head"><i class="diagnostic-pulse done"></i>检测完成 · 设备状态正常</div>'+
    '<div class="diagnostic-steps">'+
    '<div class="diagnostic-step"><span>急停回路与安全互锁</span><b class="pass">正常</b></div>'+
    '<div class="diagnostic-step"><span>主轴温度与负载检测</span><b class="pass">36.6℃ · 正常</b></div>'+
    '<div class="diagnostic-step"><span>控制面板通信</span><b class="pass">连接正常</b></div>'+
    '<div class="diagnostic-step"><span>驱动与供电状态</span><b class="pass">正常</b></div></div>'+
    '<div class="diagnostic-result">检测结果：未发现异常。设备已恢复为<strong>正常待运行</strong>状态，可等待教师下发实训任务。</div></div>');
}
function runDevice04Check(){
  if(device04Ready){showDevice04Result();return;}
  if(device04Checking)return;
  device04Checking=true;
  const device=document.getElementById('device04');
  const status=device.querySelector('.status');
  status.textContent='检测中…';
  status.classList.remove('warn');status.classList.add('warn');
  openDeviceModal('HPY-RS03 实训台 04 · 自动检测',
    '<div class="diagnostic-box"><div class="diagnostic-head"><i class="diagnostic-pulse"></i><span id="diagnosticTitle">正在执行设备自检…</span></div>'+
    '<div class="diagnostic-steps" id="diagnosticSteps">'+
    '<div class="diagnostic-step"><span>急停回路与安全互锁</span><b>检测中</b></div>'+
    '<div class="diagnostic-step"><span>主轴温度与负载检测</span><b>等待检测</b></div>'+
    '<div class="diagnostic-step"><span>控制面板通信</span><b>等待检测</b></div>'+
    '<div class="diagnostic-step"><span>驱动与供电状态</span><b>等待检测</b></div></div>'+
    '<div class="diagnostic-progress"><i id="diagnosticProgress"></i></div>'+
    '<div class="video-hint">系统正在逐项检查安全回路、主轴状态、控制通信与驱动供电，请稍候…</div></div>');
  const steps=[
    ['急停回路与安全互锁','正常'],
    ['主轴温度与负载检测','36.6℃ · 正常'],
    ['控制面板通信','连接正常'],
    ['驱动与供电状态','正常']
  ];
  let index=0;
  const advance=()=>{
    const rows=document.querySelectorAll('#diagnosticSteps .diagnostic-step b');
    if(index>0&&rows[index-1]){rows[index-1].textContent=steps[index-1][1];rows[index-1].classList.add('pass');}
    if(index<steps.length){
      if(rows[index])rows[index].textContent='检测中…';
      const progress=document.getElementById('diagnosticProgress');
      if(progress)progress.style.width=((index+1)/steps.length*100)+'%';
      index++;
      device04Timer=setTimeout(advance,650);
    }else{
      device04Checking=false;updateDevice04Ready();
      const title=document.getElementById('diagnosticTitle');
      if(title){title.textContent='检测完成 · 设备状态正常';title.previousElementSibling?.classList.add('done');}
      const hint=document.querySelector('#modalBody .video-hint');
      if(hint)hint.outerHTML='<div class="diagnostic-result">检测结果：未发现异常。设备已恢复为<strong>正常待运行</strong>状态，可等待教师下发实训任务。</div>';
      toast('实训台 04 检测完成：设备正常，待运行');
    }
  };
  device04Timer=setTimeout(advance,650);
}
function selectDevice(el,n){
  document.querySelectorAll('.device').forEach(x=>x.classList.remove('selected'));
  el.classList.add('selected');
  if(n===4){runDevice04Check();return;}
  const currentState=el.classList.contains('running')?'运行中':el.classList.contains('ready')?'正常·待运行':'启动中';
  openDeviceModal('HPY-RS03 实训台 '+String(n).padStart(2,'0'),
    '<p>设备型号：HPY-RS03 立式一体化实训控制台</p>'+
    '<p>设备状态：'+currentState+'</p>'+
    '<p>控制组件：数控显示屏、实体按键、急停按钮、手轮、三色信号灯</p>'+
    '<p>当前主轴转速：'+(currentState==='运行中'?'3200':'0')+' rpm　设备温度：36.5 ℃</p>'+
    '<p>说明：当前数据为数字孪生演示状态，可接入真实设备数据。</p>');
}
function showPanel(type){const title=document.getElementById('modalTitle'),body=document.getElementById('modalBody');const data={overview:['实训总览','<p>实训室设备共 7 台，在线 6 台，设备综合运行率 93.8%。</p><p>当前课堂实训任务：智能制造基础操作与数控编程。</p>'],devices:['设备管理','<p>HPY-RS03 立式一体化实训控制台共 7 台。</p><p>设备包含操作面板、急停按钮、手轮、三色信号灯与显示终端。</p>'],data:['实训数据分析','<p>今日实训 56 人，已到课 52 人，已请假 4 人；已完成任务 86 项，待完成任务 12 项。</p><p>平均实训效率 96.8%，设备健康指数 96%。</p>'],camera:['视频监控','<p>CAM-01 实训室全景监控模拟窗口在线。</p><p>当前页面展示的是监控界面示意，并非真实摄像头视频流。</p>']}[type];title.textContent=data[0];body.innerHTML=data[1];document.getElementById('modalMask').classList.add('show');}


/* ===== 理论考试：五套独立试卷与逐题判分 ===== */

const theoryPapers=[
 {id:'A',title:'第一套：数控基础与编程',tag:'基础入门',level:'基础',questions:[
  ['数控机床开机后，通常应首先执行哪项操作？',['直接启动自动加工程序','检查机床状态并按要求回参考点','立即提高主轴转速','关闭安全防护装置'],1,'开机后先确认急停、润滑、气压等状态，并按机床要求回参考点。'],
  ['G00 指令通常表示什么？',['直线插补切削','顺时针圆弧插补','快速定位','程序暂停'],2,'G00 为快速定位指令，不作为常规切削进给指令。'],
  ['数控程序中的 F 字通常指定什么？',['主轴转速','进给速度','刀具编号','坐标系编号'],1,'F 用于指定进给速度，单位取决于编程方式。'],
  ['G01 指令通常表示什么？',['直线插补','快速定位','主轴停止','程序结束'],0,'G01 为直线插补，刀具按设定进给速度沿直线运动。'],
  ['数控程序中的 S 字通常表示什么？',['刀具长度','主轴转速','进给倍率','工件编号'],1,'S 通常用于指定主轴转速。'],
  ['M03 指令通常用于控制什么？',['主轴正转','主轴反转','冷却液关闭','程序结束'],0,'常见数控系统中 M03 表示主轴正转。'],
  ['程序中的绝对坐标编程常用哪一个指令？',['G91','G90','G04','M05'],1,'G90 通常表示绝对值编程，G91 通常表示增量值编程。'],
  ['加工程序中，M30 通常表示什么？',['主轴启动','程序结束并复位','刀具补偿取消','冷却液开启'],1,'M30 常用于程序结束并返回程序起始状态。'],
  ['数控机床坐标轴方向与位置基准通常由什么建立？',['回参考点操作','更换刀具','清理切屑','关闭显示屏'],0,'回参考点可建立机床坐标系的位置基准。'],
  ['程序运行前进行图形仿真的主要作用是什么？',['替代工件测量','检查刀具轨迹及潜在干涉','改变材料硬度','自动修复机械故障'],1,'仿真可提前检查轨迹、坐标设置及可能的碰撞干涉。']
 ]},
 {id:'B',title:'第二套：安全操作与设备维护',tag:'安全规范',level:'基础',questions:[
  ['机床加工时，防护门应处于什么状态？',['保持打开便于观察','按设备要求关闭并确认互锁有效','用工具顶住门开关','加工中随时伸手调整'],1,'加工时应按安全规程关闭防护门，确保安全互锁有效。'],
  ['发现急停按钮或安全互锁失效，应如何处理？',['继续低速加工','安排同学看护后加工','停止使用并报告检修','屏蔽安全互锁'],2,'安全装置失效时不得继续作业，应停机并报告处理。'],
  ['清理机床切屑时，正确做法是什么？',['用手直接抓取','使用合适的专用工具并遵守停机要求','机床高速运行时清理','用压缩空气对人吹扫'],1,'清理切屑应使用专用工具，遵守停机和防护要求。'],
  ['加工中听到异常撞击声，首先应怎样做？',['加快进给尽快完成','按规程安全暂停或停机检查','用手扶住工件','忽略声音继续运行'],1,'异常声响可能意味着碰撞或故障，应安全停机检查原因。'],
  ['操作旋转设备时，衣着应注意什么？',['佩戴松散围巾','袖口宽松','避免宽松衣物并按要求束好长发','佩戴悬挂饰物'],2,'应避免衣物、头发或饰物卷入旋转部件。'],
  ['机床维护保养前，应重点确认什么？',['设备已按规程停机并隔离能源','主轴保持高速','防护门打开即可','程序仍在自动运行'],0,'维护前应停机并按规定执行能源隔离，防止意外启动。'],
  ['冷却液飞溅或泄漏时，合理处理方式是什么？',['不作处理','按规定清理并检查泄漏原因','用手擦拭旋转部位','继续加工直到结束'],1,'应按现场规程处理泄漏，并检查冷却系统及防滑风险。'],
  ['使用量具测量工件前，通常应注意什么？',['工件必须处于旋转状态','按要求停止运动并清洁测量面','用量具敲击工件','忽略量具量程'],1,'测量前应确保工件安全静止，测量面清洁且量具适用。'],
  ['设备出现报警时，正确做法是什么？',['直接屏蔽报警','记录报警信息并按手册排查','反复强制启动','拔掉传感器'],1,'应记录报警内容，按设备说明和安全流程处理。'],
  ['发生人员受伤或险情时，首先应做什么？',['继续完成当前程序','优先确保人员安全并启动现场应急流程','自行拆卸设备','隐瞒事故'],1,'应立即确保人员安全，按现场应急预案报告和处置。']
 ]},
 {id:'C',title:'第三套：工件装夹与刀具对刀',tag:'工艺准备',level:'进阶',questions:[
  ['工件装夹的首要要求是什么？',['夹紧力越大越好','定位准确、夹紧可靠且避免变形','只考虑装夹速度','遮挡机床急停按钮'],1,'装夹应定位准确、夹紧可靠，并避免夹紧力导致工件变形。'],
  ['对刀操作的主要目的是什么？',['改变材料硬度','建立刀具与工件坐标系的位置关系','清除程序注释','改变主轴方向'],1,'对刀用于确定刀具相对工件坐标系的位置关系。'],
  ['工件基准面有毛刺时，可能造成什么问题？',['坐标自动修正','定位不可靠和测量误差','主轴自动停止','刀具寿命必然增加'],1,'毛刺会影响定位贴合，导致装夹和测量误差。'],
  ['刀具长度补偿主要用于补偿什么？',['刀具长度差异','工件颜色差异','冷却液温度','主轴噪声'],0,'刀具长度补偿用于修正不同刀具长度带来的 Z 向位置差异。'],
  ['装夹薄壁工件时，应特别注意什么？',['使用过大夹紧力','合理支撑并控制夹紧力，防止变形','只夹持一个角','取消定位基准'],1,'薄壁件刚性较弱，应合理支撑并控制夹紧力。'],
  ['更换刀具后，通常需要重新确认什么？',['刀具补偿和相关参数','显示器亮度','机床颜色','操作员工号格式'],0,'更换刀具后应核对刀具号、长度/半径补偿等参数。'],
  ['对刀过程中发现刀具与工件位置异常，应如何处理？',['强行执行加工','停止操作并重新核对对刀步骤','提高主轴转速','忽略偏差'],1,'位置异常应停止后核查对刀基准、偏置和操作步骤。'],
  ['工件定位时使用基准面，主要为了什么？',['让工件外观更亮','建立稳定、可重复的位置参考','增加切削热量','减少程序行数'],1,'基准面为工件定位提供统一参考，保证加工位置一致。'],
  ['刀具伸出长度过长，可能带来什么影响？',['刚性下降、振动风险增加','自动提高精度','切削力消失','工件无需夹紧'],0,'刀具悬伸过长会降低系统刚性，增加振动和变形风险。'],
  ['装夹完成后，正式加工前应检查什么？',['夹紧状态、干涉空间及坐标设置','只检查工件颜色','只检查照明','无需检查即可运行'],0,'应确认夹紧可靠、刀具路径无干涉且坐标与程序设置正确。']
 ]},
 {id:'D',title:'第四套：切削参数与加工工艺',tag:'加工工艺',level:'进阶',questions:[
  ['切削速度主要与哪些因素有关？',['工件材料、刀具材料及加工条件','屏幕分辨率','操作台颜色','程序文件名'],0,'切削速度需结合工件材料、刀具材料和加工条件选择。'],
  ['进给量设置过大，可能导致什么？',['切削负荷增大、表面质量下降','刀具永不磨损','机床功率需求为零','加工时间必然变长'],0,'进给量过大可能增加切削力、振动和表面粗糙度。'],
  ['粗加工通常优先考虑什么？',['高效率去除余量并保证合理工艺安全','只追求镜面表面','完全不留余量','取消工件装夹'],0,'粗加工主要高效去除大部分余量，同时保证工艺安全和稳定。'],
  ['精加工通常更关注什么？',['尺寸精度和表面质量','尽可能大的切深','忽略刀具磨损','不检查尺寸'],0,'精加工通常关注尺寸精度、形位精度和表面质量。'],
  ['切削液的常见作用不包括哪一项？',['冷却','润滑','排屑辅助','替代工件夹紧'],3,'切削液可冷却、润滑和辅助排屑，不能替代夹紧装置。'],
  ['刀具磨损严重时，可能出现什么现象？',['尺寸偏差和表面质量变差','加工精度自动提高','切削力必然为零','工件自动定位'],0,'刀具磨损会影响切削状态、尺寸精度和表面质量。'],
  ['加工中出现积屑瘤，可能影响什么？',['切削刃状态和工件表面质量','机床网络名称','工件标签字体','急停按钮颜色'],0,'积屑瘤会改变实际切削刃形态，影响表面质量和尺寸。'],
  ['选择切削参数时，正确做法是什么？',['不考虑刀具厂商建议','结合材料、刀具、机床能力和工艺要求','所有材料使用同一参数','参数越高越好'],1,'参数应综合材料、刀具、机床刚性及加工要求合理选择。'],
  ['加工中工件表面出现明显振纹，应重点检查什么？',['装夹刚性、刀具状态和切削参数','键盘布局','屏幕壁纸','操作员头像'],0,'振纹可能与系统刚性、刀具磨损或切削参数不合理有关。'],
  ['加工余量的设置应考虑什么？',['前后工序能力和最终精度要求','随机设定','仅看工件颜色','与工艺无关'],0,'加工余量应结合毛坯、工序安排、变形及最终精度要求确定。']
 ]},
 {id:'E',title:'第五套：质量检测与综合应用',tag:'质量检验',level:'综合',questions:[
  ['测量外径尺寸常用哪种量具？',['外径千分尺或游标卡尺','角尺以外的任何工具','油枪','扳手'],0,'外径尺寸可按精度要求选用外径千分尺或游标卡尺。'],
  ['测量结果超出图纸公差范围，正确做法是什么？',['直接交付','记录结果并按质量流程隔离、复核和处理','修改量具读数','隐瞒偏差'],1,'超差件应记录并按质量流程复核、标识和处置。'],
  ['加工首件检验的主要目的是什么？',['确认工艺和程序能否稳定满足要求','替代所有后续检验','减少图纸内容','提高主轴转速'],0,'首件检验用于验证工艺、程序和装夹等是否满足质量要求。'],
  ['游标卡尺读数前，应注意什么？',['检查零位并确认测量面清洁','随意倾斜测量','用力夹到工件变形','忽略量程'],0,'测量前检查零位、量程和测量面状态，可减少测量误差。'],
  ['同一尺寸多次测量结果差异较大，可能说明什么？',['测量方法、定位或工件状态不稳定','工件自动合格','量具无需校验','尺寸公差自动扩大'],0,'重复性差可能来自测量方法、定位、温度或量具状态等因素。'],
  ['加工完成后，工件去毛刺应注意什么？',['保护基准面和已加工表面','随意磨掉尺寸边缘','不做任何防护','在机床运行时徒手处理'],0,'去毛刺应避免损伤基准面、精加工表面和锐边尺寸。'],
  ['形位公差主要用于控制什么？',['形状和位置误差','材料颜色','工件重量标签','机床电压显示格式'],0,'形位公差用于限制实际要素的形状、方向、位置和跳动等误差。'],
  ['质量记录中最重要的是保证什么？',['数据真实、可追溯','只记录合格件','允许事后随意修改','不写检验依据'],0,'质量记录应真实、完整并可追溯，便于分析和质量管理。'],
  ['发现加工尺寸呈持续偏移趋势，应如何处理？',['分析刀具磨损、热变形及坐标偏置等原因','继续不检查','直接删除检测记录','放宽图纸要求'],0,'持续偏移可能与刀具磨损、热变形或坐标偏置变化有关，应查明原因。'],
  ['最终检验时，检验依据通常是什么？',['产品图样、技术要求和检验规范','个人感觉','工件颜色','设备开机时间'],0,'最终检验应依据图样、技术要求和适用检验规范进行。']
 ]}
];
let theoryQuestions=theoryPapers[0].questions.map(q=>({q:q[0],o:q[1],a:q[2],e:q[3]}));
let activeTheoryPaper=theoryPapers[0];
let theoryAnswers={};
let theorySubmitted=false;
function openTheoryExam(){
 theoryAnswers={};theorySubmitted=false;activeTheoryPaper=null;
 document.getElementById('theoryExamMask').classList.add('show');
 renderTheorySelection();
}
function renderTheorySelection(){
 const list=document.getElementById('theoryQuestionList');
 document.querySelector('.theory-meta').innerHTML='<span>可选试卷：5 套</span><span>每套 10 题</span><span>每题 10 分</span><span>满分 100 分</span>';
 document.querySelector('.theory-progress').style.display='none';
 document.querySelector('.theory-actions').style.display='none';
 document.getElementById('theoryExamResult').classList.remove('show');
 list.innerHTML='<div style="margin:8px 0 14px;color:#8fc6d5;font-size:11px">请选择一套试卷开始答题。每套题目独立，提交后显示本套答案与解析。</div>'+
 theoryPapers.map(p=>'<button type="button" onclick="selectTheoryPaper(\''+p.id+'\')" style="display:block;width:100%;text-align:left;margin:9px 0;padding:15px;border:1px solid rgba(75,184,235,.3);border-radius:6px;background:linear-gradient(100deg,rgba(14,75,100,.5),rgba(5,30,44,.75));color:#d9f5ff;cursor:pointer"><b style="font-size:13px">'+p.title+'</b><div style="display:flex;gap:8px;margin-top:7px;color:#83b8c8;font-size:10px"><span>'+p.tag+'</span><span>难度：'+p.level+'</span><span>10 道单选题</span><span>100 分</span></div></button>').join('')+
 '<div style="margin-top:12px;color:#729eaa;font-size:10px;line-height:1.8"></div>';
 document.getElementById('theoryAnsweredCount').textContent='请选择试卷';
 document.getElementById('theorySubmitBtn').disabled=true;
}
function selectTheoryPaper(paperId){
 activeTheoryPaper=theoryPapers.find(p=>p.id===paperId);
 if(!activeTheoryPaper)return;
 theoryQuestions=activeTheoryPaper.questions.map(q=>({q:q[0],o:q[1],a:q[2],e:q[3]}));
 theoryAnswers={};theorySubmitted=false;
 document.querySelector('.theory-meta').innerHTML='<span>'+activeTheoryPaper.title+'</span><span>10 道单选题</span><span>每题 10 分</span><span>满分 100 分</span>';
 document.querySelector('.theory-progress').style.display='block';
 document.querySelector('.theory-actions').style.display='flex';
 document.getElementById('theorySubmitBtn').disabled=false;
 document.getElementById('theorySubmitBtn').textContent='提交试卷';
 renderTheoryExam();
}
function closeTheoryExam(event){
 if(!event||event.target.id==='theoryExamMask')document.getElementById('theoryExamMask').classList.remove('show');
}
function renderTheoryExam(){
 if(!activeTheoryPaper){renderTheorySelection();return;}
 document.querySelector('.theory-progress').style.display='block';
 document.querySelector('.theory-actions').style.display='flex';
 document.getElementById('theorySubmitBtn').disabled=theorySubmitted;

 const list=document.getElementById('theoryQuestionList');
 list.innerHTML=theoryQuestions.map((item,index)=>{
  const selected=theoryAnswers[index];
  return '<article class="theory-question"><h3><span class="theory-qno">第 '+(index+1)+' 题</span>'+item.q+'</h3>'+
   item.o.map((option,oi)=>{
    let cls='theory-option';
    if(theorySubmitted&&oi===item.a)cls+=' correct';
    else if(theorySubmitted&&selected===oi&&oi!==item.a)cls+=' wrong';
    return '<label class="'+cls+'"><input type="radio" name="theoryQ'+index+'" value="'+oi+'" '+(selected===oi?'checked':'')+' '+(theorySubmitted?'disabled':'')+' onchange="selectTheoryAnswer('+index+','+oi+')"><span>'+String.fromCharCode(65+oi)+'. '+option+'</span></label>';
   }).join('')+
   (theorySubmitted?'<div class="theory-explain">正确答案：'+String.fromCharCode(65+item.a)+'。'+item.e+'</div>':'')+
   '</article>';
 }).join('');
 const count=Object.keys(theoryAnswers).length;
 document.getElementById('theoryAnsweredCount').textContent='已答 '+count+' / '+theoryQuestions.length+' 题';
 document.getElementById('theoryProgressBar').style.width=(count/theoryQuestions.length*100)+'%';
 document.getElementById('theorySubmitBtn').disabled=theorySubmitted;
 const result=document.getElementById('theoryExamResult');
 if(!theorySubmitted){result.classList.remove('show');result.innerHTML='';}
}
function selectTheoryAnswer(questionIndex,optionIndex){
 if(theorySubmitted)return;
 theoryAnswers[questionIndex]=optionIndex;
 renderTheoryExam();
}
function submitTheoryExam(){
 if(theorySubmitted)return;
 const unanswered=theoryQuestions.length-Object.keys(theoryAnswers).length;
 if(unanswered>0&&!confirm('还有 '+unanswered+' 道题未作答，确定提交吗？'))return;
 let correct=0;
 theoryQuestions.forEach((q,i)=>{if(theoryAnswers[i]===q.a)correct++;});
 const score=correct*10;
 theorySubmitted=true;renderTheoryExam();
 const result=document.getElementById('theoryExamResult');
 result.innerHTML='<div>本套试卷成绩</div><strong>'+score+' 分</strong><div>答对 '+correct+' 题，答错 '+(theoryQuestions.length-correct)+' 题。'+(score>=60?'达到 60 分及格线。':'未达到 60 分及格线，建议复习错题。')+'</div><div class="theory-explain">可返回试卷列表，选择其他套题继续作答。</div>';
 result.classList.add('show');
 document.getElementById('theorySubmitBtn').textContent='已提交';
}
function resetTheoryExam(){
 theoryAnswers={};theorySubmitted=false;renderTheoryExam();
}

function openVideoDemo(){
  const mask=document.getElementById('videoModal');
  const video=document.getElementById('operationVideo');
  const empty=document.getElementById('videoEmpty');
  const source=document.getElementById('operationVideoSource');
  const videoSrc=source ? source.getAttribute('src') : '';
  const hasVideo=!!videoSrc && /^https?:\/\//i.test(videoSrc);
  mask.classList.add('show');
  if(hasVideo){
    video.style.display='block';empty.style.display='none';video.load();
    const playPromise=video.play();
    if(playPromise && typeof playPromise.catch==='function')playPromise.catch(()=>{});
  }else{
    video.pause();video.style.display='none';empty.style.display='block';
  }
}
function closeVideoDemo(e){
  if(e && e.target.id!=='videoModal')return;
  const video=document.getElementById('operationVideo');
  video.pause();
  document.getElementById('videoModal').classList.remove('show');
}

function closePanel(e){if(!e||e.target.id==='modalMask')document.getElementById('modalMask').classList.remove('show');}
function resetCameraView(){window.dispatchEvent(new Event('reset-twin-camera'));toast('三维视角已复位');}
function toggleAlarm(){
 const button=document.getElementById('alarmBtn');
 const pending=[...document.querySelectorAll('#equipmentList .device.inspect')];
 alarmOn=true;
 if(button)button.classList.add('active');
 if(pending.length){
  const rows=pending.map(el=>{
   const id=el.getAttribute('data-device')||'';
   const name=(el.querySelector('span')?.textContent||('实训台 '+id)).trim();
   return '<div class="diagnostic-step"><span>'+name+'</span><b class="warn">待检查</b></div>';
  }).join('');
  openDeviceModal('设备告警 · 待检查设备',
   '<div class="diagnostic-box"><div class="diagnostic-head"><i class="diagnostic-pulse"></i>发现 '+pending.length+' 台设备需要检查</div>'+
   '<div class="diagnostic-steps">'+rows+'</div>'+
   '<div class="diagnostic-result">请点击左侧设备列表中的对应机床，完成设备自检。检查通过后，该设备会自动从待检查列表中移除。</div></div>');
 }else{
  openDeviceModal('设备告警 · 状态检查',
   '<div class="diagnostic-box"><div class="diagnostic-head"><i class="diagnostic-pulse done"></i>设备状态正常</div>'+
   '<div class="diagnostic-result">没有设备异常，当前所有机床均无需检查。</div></div>');
 }
}
function runPatrol(){patrolOn=!patrolOn;document.getElementById('patrolBtn').classList.toggle('active',patrolOn);window.dispatchEvent(new CustomEvent('twin-patrol',{detail:patrolOn}));toast(patrolOn?'一键巡检已启动，巡检人员开始移动':'巡检结束，人员返回待命位置');}
let dispatchInProgress=false;
function dispatchTask(){
  if(!window.digitalTwinUser || window.digitalTwinUser.role!=='教师'){toast('仅教师账号可以下发实训任务');return;}
  if(dispatchInProgress){toast('实训任务正在下发，请稍候');return;}
  const available=[...document.querySelectorAll('#equipmentList .device.ready')];
  if(!available.length){
    const inspection=document.getElementById('device04');
    if(inspection&&inspection.classList.contains('inspect')){
      toast('暂无可启动设备，请先完成 04 号实训台自检');
    }else{
      toast('当前没有待启动设备');
    }
    return;
  }
  dispatchInProgress=true;
  taskNo++;
  startStudentAssessmentTask();
  document.getElementById('task').textContent='实训任务 #'+String(taskNo).padStart(4,'0');
  const button=document.querySelector('.actionbar button[onclick="dispatchTask()"]');
  if(button){button.disabled=true;button.textContent='⏳ 任务下发中';}
  openDeviceModal('实训任务下发 · 教学资源确认',
    '<div class="dispatch-report">'+
    '<div class="dispatch-success"><span class="dispatch-check">✓</span><span>教学资源已下发</span></div>'+
    '<p class="dispatch-subtitle">实训任务 #'+String(taskNo).padStart(4,'0')+' 已成功发送至课堂终端，考勤信息与教学资源同步完成。</p>'+
    '<div class="attendance-grid">'+
    '<div class="attendance-item"><strong>56</strong><small>今日实训人数</small></div>'+
    '<div class="attendance-item present"><strong>52</strong><small>已到课</small></div>'+
    '<div class="attendance-item leave"><strong>04</strong><small>未到（已请假）</small></div>'+
    '</div>'+
    '<div class="section-label">本次下发教学资源</div>'+
    '<div class="dispatch-resource-list"><span><i>✓</i>实训任务指导书</span><span><i>✓</i>操作教学资料</span><span><i>✓</i>安全规范</span><span><i>✓</i>设备操作流程</span></div>'+
    '<div class="dispatch-footnote" id="dispatchProgressText">设备启动指令已发送，正在按顺序唤醒待运行实训台…</div>'+
    '</div>');
  toast('教学资源已下发，设备正在依次启动');
  let index=0;
  const startNext=()=>{
    if(index>=available.length){
      dispatchInProgress=false;
      if(button){button.disabled=false;button.textContent='⇧ 实训任务下发';}
      const online=document.getElementById('onlineCount')?.textContent||'00';
      toast('任务下发完成：当前 '+online+' 台设备在线运行');
      const progressText=document.getElementById('dispatchProgressText');
      if(progressText)progressText.textContent='设备启动完成：当前 '+online+' 台设备在线运行，教学资源已全部下发。';
      const state=document.getElementById('systemState');
      if(state)state.textContent='运行中';
      const stateHint=document.getElementById('systemStateHint');
      if(stateHint)stateHint.textContent='实训设备已全部启动';
      publishSharedRuntimeState({taskActive:true,taskId:studentTaskId,systemState:'实训进行中',systemHint:'设备已启动，等待学生进行数控加工实操'});
      return;
    }
    const device=available[index++];
    if(!device.isConnected||!device.classList.contains('ready')){setTimeout(startNext,350);return;}
    const badge=device.querySelector('.status');
    device.classList.add('starting');
    if(badge)badge.textContent='启动中…';
    setTimeout(()=>{
      setDeviceState(device,'running','运行中');
      toast('HPY-RS03 实训台 '+device.dataset.device+' 已启动');
      setTimeout(startNext,420);
    },750);
  };
  startNext();
}

/* ===== 学生真实操作检测逻辑：只接收真实网关推送，不生成演示成绩 ===== */
let studentSocket=null,studentSocketUrl='',studentTaskActive=false,studentRecords=new Map(),studentTaskId='',studentTaskStartedAt=0,studentSessionResetAt=0,selectedStudentId='';
// 未绑定学号的实操过程：按任务号+设备号暂存，学生完成实操后再输入学号认领。
let pendingPracticalRecords=new Map(),studentIdSubmitKey='';
const studentStepDefs=[
  {key:'safety_check',label:'安全检查',aliases:['安全检查','安全确认','safety','safety_check'],score:20},
  {key:'clamping',label:'工件装夹',aliases:['工件装夹','装夹','clamping','workpiece_clamping'],score:20},
  {key:'tool_setting',label:'对刀操作',aliases:['对刀操作','对刀','tool_setting','toolsetting'],score:20},
  {key:'program_setup',label:'程序设置',aliases:['程序设置','程序录入','program_setup','program'],score:20},
  {key:'machining_check',label:'加工检查',aliases:['加工检查','加工确认','machining_check','inspection'],score:20}
];
function publishSharedStudentState(){
 const payload={type:'student-data',active:studentTaskActive,taskId:studentTaskId,taskNo:taskNo,taskStartedAt:studentTaskStartedAt,sessionResetAt:studentSessionResetAt,records:Array.from(studentRecords.values()),pending:Array.from(pendingPracticalRecords.entries()),at:Date.now()};
 try{localStorage.setItem(classroomStudentSyncKey,JSON.stringify(payload));}catch(e){}
 if(classroomChannel)try{classroomChannel.postMessage(payload);}catch(e){}
}
function applySharedStudentState(payload){
 if(!payload||payload.type!=='student-data')return;
 const incomingTaskId=String(payload.taskId||''),incomingStartedAt=Number(payload.taskStartedAt||0),incomingResetAt=Number(payload.sessionResetAt||0),incomingAt=Number(payload.at||0);
 // 当前登录会话已清空后，拒绝来自旧页面的迟到成绩广播。
 if(studentSessionResetAt&&incomingAt<studentSessionResetAt)return;
 if(incomingResetAt>studentSessionResetAt)studentSessionResetAt=incomingResetAt;
 // 新任务已开始后，拒绝旧标签页迟到的上一轮成绩广播，避免旧记录重新覆盖空表。
 if(studentTaskId&&incomingTaskId===studentTaskId&&studentTaskStartedAt&&incomingStartedAt<studentTaskStartedAt)return;
 if(studentTaskId&&incomingTaskId!==studentTaskId){
  const currentNo=Number(String(studentTaskId).split('-')[0]),incomingNo=Number(incomingTaskId.split('-')[0]);
  if(Number.isFinite(currentNo)&&Number.isFinite(incomingNo)&&incomingNo<currentNo)return;
 }
 studentTaskActive=!!payload.active;studentTaskId=incomingTaskId;studentTaskStartedAt=incomingStartedAt;
 if(Array.isArray(payload.records)){
  studentRecords=new Map(payload.records.filter(r=>r&&r.studentId).map(r=>[String(r.studentId),r]));
 }
 if(Array.isArray(payload.pending)){
  pendingPracticalRecords=new Map(payload.pending.filter(x=>Array.isArray(x)&&x.length===2&&x[1]).map(x=>[String(x[0]),x[1]]));
 }
 const taskLabel=document.getElementById('task');
 if(taskLabel&&studentTaskActive)taskLabel.textContent='实训任务 #'+studentTaskId;
 if(studentTaskActive)publishSharedRuntimeState({taskActive:true,taskId:studentTaskId});
 renderStudentOverview();
 const subtitle=document.getElementById('studentReportSubtitle');
 if(subtitle)subtitle.textContent=studentTaskActive?'当前任务 #'+studentTaskId+' · 教师已开启检测数据接入':'等待教师下发实训任务';
 if(document.getElementById('studentReportMask')&&document.getElementById('studentReportMask').classList.contains('show'))refreshStudentReportLive();
 if(window.digitalTwinUser&&window.digitalTwinUser.role==='学生')maybePromptStudentId();
}
function handleClassroomSyncMessage(payload){
 if(!payload)return;
 if(payload.type==='devices')applySharedDeviceStates(payload.states);
 if(payload.type==='student-data')applySharedStudentState(payload);
 if(payload.type==='runtime-state')applySharedRuntimeState(payload);
}
let sharedRuntimeState={taskActive:false,taskId:'',systemState:'待启动',systemHint:'等待实训任务下发',studentInCnc:false,studentStatus:'未进入实操'};
function publishSharedRuntimeState(patch){
 if(patch)Object.assign(sharedRuntimeState,patch);
 sharedRuntimeState.at=Date.now();
 const payload=Object.assign({type:'runtime-state'},sharedRuntimeState);
 try{localStorage.setItem(classroomRuntimeSyncKey,JSON.stringify(payload));}catch(e){}
 if(classroomChannel)try{classroomChannel.postMessage(payload);}catch(e){}
 applySharedRuntimeState(payload);
}
function applySharedRuntimeState(payload){
 if(!payload||payload.type!=='runtime-state')return;
 sharedRuntimeState=Object.assign({},sharedRuntimeState,payload);
 const state=document.getElementById('systemState'),hint=document.getElementById('systemStateHint');
 if(state)state.textContent=String(payload.systemState||'待启动');
 if(hint)hint.textContent=String(payload.systemHint||'等待实训任务下发');
 const task=document.getElementById('task');
 if(task&&payload.taskActive&&payload.taskId)task.textContent='实训任务 #'+String(payload.taskId);
 const cncStatus=document.getElementById('studentCncStatus');
 if(cncStatus)cncStatus.textContent=String(payload.studentStatus||'未进入实操');
}


function loadClassroomSharedState(){
 [classroomDeviceSyncKey,classroomStudentSyncKey,classroomRuntimeSyncKey].forEach(function(key){
  try{var raw=localStorage.getItem(key);if(raw)handleClassroomSyncMessage(JSON.parse(raw));}catch(e){}
 });
 // 仅在新版本的独立状态键都不存在时，才读取旧版单键数据，避免旧数据覆盖新状态。
 try{
  if(!localStorage.getItem(classroomDeviceSyncKey)&&!localStorage.getItem(classroomStudentSyncKey)&&!localStorage.getItem(classroomRuntimeSyncKey)){
   var legacy=localStorage.getItem(classroomSyncKey);if(legacy)handleClassroomSyncMessage(JSON.parse(legacy));
  }
 }catch(e){}
}
window.addEventListener('storage',function(event){
 if(!event.newValue||![classroomDeviceSyncKey,classroomStudentSyncKey,classroomRuntimeSyncKey,classroomSyncKey].includes(event.key))return;
 try{handleClassroomSyncMessage(JSON.parse(event.newValue));}catch(e){}
});
if(classroomChannel)classroomChannel.onmessage=function(event){handleClassroomSyncMessage(event.data);};
function escapeStudentHtml(value){
 return String(value==null?'':value).replace(/[&<>"']/g,function(ch){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch];});
}
function setStudentFeedStatus(message,state){
 const el=document.getElementById('studentFeedStatus');if(!el)return;
 el.className='student-feed-status'+(state?' '+state:'');
 const span=el.querySelector('span');if(span)span.textContent=message;
}
function startStudentAssessmentTask(){
 // 教师每次下发新任务，都开启独立成绩批次；上一轮记录不带入本轮。
 studentTaskActive=true;studentTaskId=String(taskNo).padStart(4,'0');studentTaskStartedAt=Date.now();
 studentRecords=new Map();pendingPracticalRecords=new Map();studentIdSubmitKey='';
 try{localStorage.removeItem(classroomStudentSyncKey);}catch(e){}
 selectedStudentId='';
 publishSharedRuntimeState({taskActive:true,taskId:studentTaskId,systemState:'任务下发中',systemHint:'教师已下发任务，设备正在启动',studentInCnc:false,studentStatus:'等待学生进入实操'});
 publishSharedStudentState();
 renderStudentOverview();
 const subtitle=document.getElementById('studentReportSubtitle');
 if(subtitle)subtitle.textContent='当前任务 #'+studentTaskId+' · 正在接收真实设备操作记录';
 toast('真实操作检测已开启，等待真实设备数据上报');
}
window.addEventListener('cnc-sim-training-evidence',function(ev){
 const d=ev&&ev.detail;if(!d||!studentTaskActive||!window.digitalTwinUser||window.digitalTwinUser.role!=='学生')return;
 const u=window.digitalTwinUser||{};
 const identity=String(u.studentId||u.student_id||u.studentNo||u.student_no||u.username||u.account||'').trim();
 const deviceId='CNC-SIM-'+(identity||'STUDENT-SESSION');
 const key=getPracticalRecordKey(studentTaskId,deviceId),now=new Date().toISOString();
 let rec=pendingPracticalRecords.get(key);
 if(!rec){rec={studentId:'',name:'待学生绑定学号',device:deviceId,taskId:studentTaskId,source:'simulation',steps:{},evidence:[],firstAt:now,lastAt:now};pendingPracticalRecords.set(key,rec);}
 if(!Array.isArray(rec.evidence))rec.evidence=[];
 rec.evidence.push({action:String(d.action||''),detail:String(d.detail||''),timestamp:now,source:'simulation'});
 rec.steps[d.step]={passed:!!d.passed,detail:String(d.detail||'数控仿真操作事件已记录'),timestamp:now,source:'simulation'};
 rec.lastAt=now;
 if(practicalRecordComplete(rec)&&!rec.completedAt)rec.completedAt=now;
 publishSharedStudentState();refreshStudentPracticalPanel();
 if(practicalRecordComplete(rec))maybePromptStudentId();
});
function normalizeStudentStep(value){
 const v=String(value||'').trim().toLowerCase();
 for(const step of studentStepDefs){if(step.aliases.some(a=>String(a).toLowerCase()===v))return step.key;}
 return '';
}
function isStudentOperationPassed(value){
 if(value===true||value===1)return true;
 const v=String(value==null?'':value).trim().toLowerCase();
 return ['pass','passed','success','ok','正常','合格','完成','通过','true','1'].includes(v);
}
function renderStudentOverview(){
 const rows=Array.from(studentRecords.values());
 const completed=rows.filter(r=>studentStepDefs.every(st=>!!r.steps[st.key]));
 const passed=completed.filter(r=>studentScore(r)>=60);
 const avg=completed.length?Math.round(completed.reduce((sum,r)=>sum+studentScore(r),0)/completed.length):null;
 const set=(id,v)=>{const el=document.getElementById(id);if(el)el.textContent=v;};
 set('studentTotal',rows.length?String(rows.length):'--');
 set('studentCompleted',rows.length?String(completed.length):'--');
 set('studentAverage',avg===null?'--':String(avg));
 set('studentPassRate',completed.length?String(Math.round(passed.length/completed.length*100)):'--');
}
function enableStudentPracticalPanelDrag(){
 const panel=document.getElementById('studentPracticalPanel');
 const handle=document.getElementById('studentPracticalPanelDrag');
 if(!panel||!handle||handle.dataset.dragReady==='1')return;
 handle.dataset.dragReady='1';
 let dragging=false,pointerId=null,offsetX=0,offsetY=0;
 handle.addEventListener('pointerdown',function(e){
  if(e.target.closest('button'))return;
  const rect=panel.getBoundingClientRect();
  dragging=true;pointerId=e.pointerId;
  offsetX=e.clientX-rect.left;offsetY=e.clientY-rect.top;
  panel.style.left=rect.left+'px';panel.style.top=rect.top+'px';
  panel.style.right='auto';panel.style.bottom='auto';panel.style.transform='none';
  handle.setPointerCapture(pointerId);
  e.preventDefault();
 });
 handle.addEventListener('pointermove',function(e){
  if(!dragging||e.pointerId!==pointerId)return;
  const maxLeft=Math.max(0,window.innerWidth-panel.offsetWidth);
  const maxTop=Math.max(0,window.innerHeight-panel.offsetHeight);
  const left=Math.min(maxLeft,Math.max(0,e.clientX-offsetX));
  const top=Math.min(maxTop,Math.max(0,e.clientY-offsetY));
  panel.style.left=left+'px';panel.style.top=top+'px';
 });
 function stopDrag(e){
  if(!dragging|| (e&&pointerId!==null&&e.pointerId!==pointerId))return;
  dragging=false;pointerId=null;
 }
 handle.addEventListener('pointerup',stopDrag);
 handle.addEventListener('pointercancel',stopDrag);
 window.addEventListener('resize',function(){
  if(panel.style.display==='none')return;
  const rect=panel.getBoundingClientRect();
  panel.style.left=Math.max(0,Math.min(window.innerWidth-panel.offsetWidth,rect.left))+'px';
  panel.style.top=Math.max(0,Math.min(window.innerHeight-panel.offsetHeight,rect.top))+'px';
 });
}
function openStudentPracticalPanel(){const p=document.getElementById('studentPracticalPanel');if(p){p.style.display='block';enableStudentPracticalPanelDrag();}refreshStudentPracticalPanel();}
const studentDrawingFiles=[
 {id:'01',name:'传动轴中段零件图',src:'https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/main/assets/drawings/01.webp'},
 {id:'02',name:'法兰零件图',src:'https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/main/assets/drawings/02.webp'},
 {id:'03',name:'传动轴中段零件图（原图）',src:'https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/main/assets/drawings/03.webp'},
 {id:'04',name:'传动轴装配图',src:'https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/main/assets/drawings/04.webp'},
 {id:'05',name:'数控铣零件1图',src:'https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/main/assets/drawings/05.webp'}
];
function openStudentDrawingPicker(){
 const box=document.getElementById('studentDrawingPicker');
 if(!box)return;
 box.style.display='block';
 document.querySelectorAll('.student-drawing-choice').forEach(function(b){b.classList.remove('active');});
 const viewer=document.getElementById('studentDrawingViewer');
 if(viewer)viewer.style.display='none';
}
let studentDrawingZoom=1;
function zoomStudentDrawing(factor){
 studentDrawingZoom=Math.max(.4,Math.min(3,studentDrawingZoom*factor));
 const img=document.getElementById('studentDrawingImage');
 if(img)img.style.width=(studentDrawingZoom*100)+'%';
}
function resetStudentDrawingZoom(){
 studentDrawingZoom=1;
 const img=document.getElementById('studentDrawingImage');
 if(img)img.style.width='100%';
}
let studentDrawingFullscreenZoom=1;
function openStudentDrawingFullscreen(){
 const source=document.getElementById('studentDrawingImage'), overlay=document.getElementById('studentDrawingFullscreen'), target=document.getElementById('studentDrawingFullscreenImage');
 const title=document.getElementById('studentDrawingTitle'), fullTitle=document.getElementById('studentDrawingFullscreenTitle');
 if(!source||!source.src||!overlay||!target)return;
 target.src=source.src;
 if(fullTitle)fullTitle.textContent=title?title.textContent:'考核图纸';
 studentDrawingFullscreenZoom=1;
 target.style.width='auto';target.style.height='auto';target.style.maxWidth='100%';target.style.maxHeight='100%';
 overlay.style.display='flex';
}
function zoomStudentDrawingFullscreen(factor){
 const target=document.getElementById('studentDrawingFullscreenImage');if(!target)return;
 studentDrawingFullscreenZoom=Math.max(.5,Math.min(4,studentDrawingFullscreenZoom*factor));
 target.style.maxWidth='none';target.style.maxHeight='none';target.style.width=(studentDrawingFullscreenZoom*100)+'%';target.style.height='auto';
}
function resetStudentDrawingFullscreen(){
 const target=document.getElementById('studentDrawingFullscreenImage');if(!target)return;
 studentDrawingFullscreenZoom=1;target.style.width='auto';target.style.height='auto';target.style.maxWidth='100%';target.style.maxHeight='100%';
 const stage=document.getElementById('studentDrawingFullscreenStage');if(stage){stage.scrollTop=0;stage.scrollLeft=0;}
}
function closeStudentDrawingFullscreen(){const overlay=document.getElementById('studentDrawingFullscreen');if(overlay)overlay.style.display='none';}
function closeStudentDrawingPicker(){
 const box=document.getElementById('studentDrawingPicker');
 if(box)box.style.display='none';
}
function showStudentDrawing(index){
 const item=studentDrawingFiles[index];
 if(!item)return;
 const viewer=document.getElementById('studentDrawingViewer');
 const img=document.getElementById('studentDrawingImage');
 const title=document.getElementById('studentDrawingTitle');
 if(!viewer||!img||!title)return;
 document.querySelectorAll('.student-drawing-choice').forEach(function(b,i){b.classList.toggle('active',i===index);});
 title.textContent=item.id+' · '+item.name;
 img.onerror=function(){this.alt='图纸加载失败，请检查仓库中的 assets/drawings/'+item.id+'.webp 文件';};
 img.src=item.src;
 viewer.style.display='flex';
}
function closeStudentPracticalPanel(){const p=document.getElementById('studentPracticalPanel');if(p)p.style.display='none';}
function getCurrentStudentPracticalRecord(){
 const list=Array.from(pendingPracticalRecords.entries()).filter(([k,r])=>String(r.taskId||studentTaskId)===String(studentTaskId));
 list.sort((a,b)=>String(b[1].lastAt||'').localeCompare(String(a[1].lastAt||'')));
 return list.length?{key:list[0][0],record:list[0][1]}:null;
}
function refreshStudentPracticalPanel(){
 const meta=document.getElementById('studentPracticalTaskMeta'),body=document.getElementById('studentPracticalSteps');if(!body)return;
 const cur=getCurrentStudentPracticalRecord();
 if(meta)meta.textContent='当前任务：'+(studentTaskId||'未下发')+' · '+(cur?'设备：'+(cur.record.device||'--'):'尚未收到设备操作记录');
 const tips=['检查急停、安全门、安全互锁及机床报警状态。','确认工件放置、定位正确并可靠夹紧。','选择正确刀具，完成对刀及工件坐标确认。','检查加工程序、坐标系、刀具号及关键指令。','运行加工并检查加工结果、尺寸及异常报警。'];
 let html='';
 studentStepDefs.forEach((st,i)=>{
  const r=cur&&cur.record.steps?cur.record.steps[st.key]:null;
  const status=r?(r.passed?'通过':'未通过'):'待检测',color=r?(r.passed?'#13764d':'#b42318'):'#7b8790';
  html+='<div style="display:flex;gap:10px;padding:10px 0;border-bottom:1px solid #dce7ed"><div style="flex:1"><b>'+(i+1)+'. '+st.label+'（20分）</b><div style="font-size:11px;color:#607887;margin-top:4px">'+tips[i]+'</div>'+(r?'<small>'+escapeStudentHtml(r.detail||'设备已上报')+'</small>':'')+'</div><b style="color:'+color+'">'+status+'</b></div>';
 });
 const n=cur?studentStepDefs.filter(st=>cur.record.steps&&cur.record.steps[st.key]).length:0;
 html+='<b style="display:block;padding-top:10px;font-size:12px">设备已检测：'+n+'/5 项'+(cur?' · 可提交记录并绑定学号':' · 尚未开始记录')+'</b>';
 body.innerHTML=html;
}
function submitStudentPracticalNow(){
 if(!studentTaskActive){toast('等待老师下发实训任务');return;}
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='学生'){toast('请使用学生账号提交实操记录');return;}
 let cur=getCurrentStudentPracticalRecord();
 if(!cur){
  const u=window.digitalTwinUser||{};
  const identity=String(u.studentId||u.student_id||u.studentNo||u.student_no||u.username||u.account||'').trim();
  const deviceId='CNC-SIM-'+(identity||'STUDENT-SESSION');
  const key=getPracticalRecordKey(studentTaskId,deviceId),now=new Date().toISOString();
  const record={studentId:'',name:'待学生绑定学号',device:deviceId,taskId:studentTaskId,source:'simulation',steps:{},evidence:[],firstAt:now,lastAt:now,submittedAsDraft:true};
  pendingPracticalRecords.set(key,record);
  publishSharedStudentState();
  cur={key:key,record:record};
 }
 studentIdSubmitKey=cur.key;
 openStudentIdSubmit(cur.key,cur.record);
}
function studentScore(record){
 const steps=record&&record.steps&&typeof record.steps==='object'?record.steps:{};
 return studentStepDefs.reduce((sum,st)=>sum+(steps[st.key]&&steps[st.key].passed?st.score:0),0);
}
function getPracticalRecordKey(taskId,deviceId){return String(taskId||studentTaskId)+'::'+String(deviceId||'').trim();}
function practicalRecordComplete(record){return !!record&&studentStepDefs.every(st=>!!(record.steps&&record.steps[st.key]));}
function maybePromptStudentId(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='学生')return;
 const completed=Array.from(pendingPracticalRecords.entries()).filter(([key,record])=>practicalRecordComplete(record)&&!record.claimedBy);
 if(!completed.length)return;
 completed.sort((a,b)=>String(b[1].lastAt||'').localeCompare(String(a[1].lastAt||'')));
 const entry=completed[0];
 if(studentIdSubmitKey===entry[0])return;
 studentIdSubmitKey=entry[0];
 openStudentIdSubmit(entry[0],entry[1]);
}
function openStudentIdSubmit(key,record){
 const mask=document.getElementById('studentIdSubmitMask');
 const device=document.getElementById('studentIdDevice');
 const task=document.getElementById('studentIdTask');
 const input=document.getElementById('studentIdInput');
 const error=document.getElementById('studentIdError');
 if(!mask||!record)return;
 mask.dataset.recordKey=key;
 if(device)device.textContent=record.device||'设备信息未提供';
 if(task)task.textContent=record.taskId||studentTaskId;
 if(input)input.value='';
 if(error)error.textContent='';
 mask.classList.add('show');
}
function closeStudentIdSubmit(){const mask=document.getElementById('studentIdSubmitMask');if(mask)mask.classList.remove('show');studentIdSubmitKey='';}
function submitPracticalStudentId(){
 const mask=document.getElementById('studentIdSubmitMask');
 const input=document.getElementById('studentIdInput');
 const error=document.getElementById('studentIdError');
 if(!mask||!input)return;
 const studentId=String(input.value||'').trim();
 if(!/^[A-Za-z0-9_-]{3,32}$/.test(studentId)){if(error)error.textContent='请输入正确的学号（3–32位字母、数字、下划线或短横线）。';return;}
 const key=mask.dataset.recordKey||'',record=pendingPracticalRecords.get(key);
 if(!record||!practicalRecordComplete(record)){if(error)error.textContent='没有找到已完成的实操记录，请确认设备操作已完成。';return;}
 if(studentRecords.has(studentId)){if(error)error.textContent='该学号本次任务已有成绩记录，请勿重复提交。';return;}
 record.studentId=studentId;record.name='学生'+studentId;record.claimedBy=studentId;record.submittedAt=new Date().toISOString();
 studentRecords.set(studentId,record);
 pendingPracticalRecords.delete(key);
 studentIdSubmitKey='';
 publishSharedStudentState();renderStudentOverview();
 if(document.getElementById('studentReportMask')&&document.getElementById('studentReportMask').classList.contains('show'))renderStudentReport();
 closeStudentIdSubmit();
 toast('学号绑定成功，实操成绩已提交');
}
function receiveStudentOperation(payload){
 if(!studentTaskActive)return;
 if(!payload||typeof payload!=='object')return;
 const incomingTask=payload.task_id||payload.taskId||payload.task_no||payload.taskNo;
 if(incomingTask!=null){
   const normalized=String(incomingTask).replace(/[^0-9]/g,'');
   if(normalized&&normalized!==studentTaskId)return;
 }
 const studentId=String(payload.student_id||payload.studentId||payload.student_no||'').trim();
 const studentName=String(payload.student_name||payload.studentName||payload.name||'').trim();
 const deviceId=String(payload.device_id||payload.deviceId||payload.device||'').trim();
 const stepKey=normalizeStudentStep(payload.operation||payload.operation_type||payload.action||payload.step);
 if(!stepKey)return;
 const passed=isStudentOperationPassed(payload.status===undefined?payload.result:payload.status);
 const now=payload.timestamp||new Date().toISOString();
 // 新流程：设备事件不带学号时，先按设备暂存真实操作过程；五个实操环节齐全后由学生输入学号。
 if(!studentId){
   if(!deviceId)return; // 没有设备标识无法安全区分不同学生的实操记录，不混合计分。
   const pendingKey=getPracticalRecordKey(studentTaskId,deviceId);
   let pending=pendingPracticalRecords.get(pendingKey);
   if(!pending){pending={studentId:'',name:'待学生绑定学号',device:deviceId,taskId:studentTaskId,steps:{},firstAt:now,lastAt:now};pendingPracticalRecords.set(pendingKey,pending);}
   pending.steps[stepKey]={passed:passed,detail:String(payload.detail||payload.message||(passed?'设备检测通过':'设备检测未通过')),timestamp:now};
   pending.lastAt=now;
   if(practicalRecordComplete(pending)&&!pending.completedAt)pending.completedAt=now;
   publishSharedStudentState();
   refreshStudentPracticalPanel();
   if(window.digitalTwinUser&&window.digitalTwinUser.role==='学生')maybePromptStudentId();
   return;
 }
 let record=studentRecords.get(studentId);
 if(!record){
   record={studentId:studentId,name:studentName||('学生'+studentId),device:deviceId||'--',steps:{},firstAt:now,lastAt:now};
   studentRecords.set(studentId,record);
 }
 if(studentName)record.name=studentName;
 if(deviceId)record.device=deviceId;
 record.steps[stepKey]={passed:passed,detail:String(payload.detail||payload.message||(passed?'设备检测通过':'设备检测未通过')),timestamp:now};
 record.lastAt=now;
 if(studentStepDefs.every(st=>!!record.steps[st.key])&&!record.completedAt)record.completedAt=now;
 renderStudentOverview();
 publishSharedStudentState();
 refreshStudentPracticalPanel();
 const reportMask=document.getElementById('studentReportMask');if(reportMask&&reportMask.classList.contains('show'))refreshStudentReportLive(record);
}
function handleStudentSocketMessage(raw){
 let data;
 try{data=JSON.parse(raw);}catch(e){return;}
 const events=Array.isArray(data)?data:(Array.isArray(data.events)?data.events:[data]);
 events.forEach(receiveStudentOperation);
}
function connectStudentFeed(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='教师'){toast('检测数据接入仅教师账号可以操作');return;}
 const input=document.getElementById('studentWsUrl');
 const url=(input&&input.value||'').trim();
 if(!/^wss?:\/\//i.test(url)){setStudentFeedStatus('地址格式不正确，请填写 ws:// 或 wss:// WebSocket 地址','error');return;}
 if(studentSocket){try{studentSocket.close();}catch(e){}studentSocket=null;}
 studentSocketUrl=url;
 setStudentFeedStatus('正在连接真实设备数据网关…','');
 try{
   studentSocket=new WebSocket(url);
   studentSocket.onopen=function(){setStudentFeedStatus('真实数据源已连接 · '+url,'connected');toast('学生操作数据源连接成功');};
   studentSocket.onmessage=function(event){handleStudentSocketMessage(event.data);};
   studentSocket.onerror=function(){setStudentFeedStatus('连接发生错误，请检查网关地址、网络及跨域 / TLS 配置','error');};
   studentSocket.onclose=function(){setStudentFeedStatus('数据源连接已关闭','');};
 }catch(err){setStudentFeedStatus('连接失败：'+String(err.message||err),'error');}
}
function disconnectStudentFeed(){
 if(studentSocket){try{studentSocket.close();}catch(e){}studentSocket=null;}
 setStudentFeedStatus('已主动断开真实操作数据源','');
}
function openStudentConnect(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='教师'){toast('检测数据接入仅教师账号可以操作');return;}
 const mask=document.getElementById('studentConnectMask');mask.classList.add('show');
 const input=document.getElementById('studentWsUrl');if(input&&studentSocketUrl)input.value=studentSocketUrl;
}
function closeStudentConnect(event){
 if(!event||event.target.id==='studentConnectMask')document.getElementById('studentConnectMask').classList.remove('show');
}
function openStudentReport(){
 const mask=document.getElementById('studentReportMask');
 if(!mask){toast('成绩报告窗口未加载，请刷新页面后重试');return;}
 if(!studentTaskActive){
  if(window.digitalTwinUser&&window.digitalTwinUser.role==='学生'){
   toast('等待老师下发实训任务');
  }else{
   toast('请先点击“实训任务下发”，再查看本次学生检测结果');
  }
  return;
 }
 try{
  renderStudentReport();
  mask.classList.add('show');
  mask.setAttribute('aria-hidden','false');
 }catch(err){
  console.error('打开学生成绩报告失败：',err);
  toast('成绩报告加载失败，请检查学生检测记录后重试');
 }
}
function closeStudentReport(event){
 const mask=document.getElementById('studentReportMask');
 if(!mask)return;
 if(event && event.target!==mask)return;
 mask.classList.remove('show');
 mask.setAttribute('aria-hidden','true');
}
function renderStudentReport(){
 const body=document.getElementById('studentReportContent');if(!body)return;
 const rows=Array.from(studentRecords.values()).sort((a,b)=>studentScore(b)-studentScore(a));
 const completed=rows.filter(r=>studentStepDefs.every(st=>!!r.steps[st.key]));
 const passed=completed.filter(r=>studentScore(r)>=60);
 const avg=completed.length?Math.round(completed.reduce((sum,r)=>sum+studentScore(r),0)/completed.length):'--';
 const connected=studentSocket&&studentSocket.readyState===WebSocket.OPEN;
 let html='<div class="student-kpis">'+
 '<div class="student-kpi"><small>本次检测学生</small><strong>'+rows.length+'</strong></div>'+
 '<div class="student-kpi"><small>已完成测试</small><strong>'+completed.length+'</strong></div>'+
 '<div class="student-kpi"><small>已完成学生平均分</small><strong>'+avg+'</strong></div>'+
 '<div class="student-kpi"><small>合格率（≥60分）</small><strong>'+(completed.length?Math.round(passed.length/completed.length*100)+'%':'--')+'</strong></div></div>'+
 '<div class="student-feed-status '+(connected?'connected':'')+'"><i></i><span>'+(connected?'真实设备数据流已连接':'真实设备数据流未连接')+' · '+(studentTaskActive?'当前任务 #'+studentTaskId:'尚未下发任务')+'</span></div>';
 if(!rows.length){
   html+='<div class="student-empty">当前任务尚未收到学生真实操作记录。<br>请先连接设备数据网关，并让学生在实训设备上完成操作。</div>';
 }else{
   html+='<div class="student-report-table-wrap"><table class="student-report-table"><thead><tr><th>学生姓名</th><th>学号</th><th>实训设备</th><th>完成环节</th><th>测试成绩</th><th>测试状态</th><th>最近上报</th></tr></thead><tbody>';
   rows.forEach(record=>{
     const count=studentStepDefs.filter(st=>!!record.steps[st.key]).length;
     const done=count===studentStepDefs.length;
     const score=studentScore(record);
     const status=done?(score>=60?'合格':'未合格'):'进行中';
     const cls=done?(score>=60?'student-pass':'student-fail'):'student-pending';
     html+='<tr data-student-key="'+escapeStudentHtml(record.studentId)+'"><td>'+escapeStudentHtml(record.name)+'</td><td>'+escapeStudentHtml(record.studentId)+'</td><td>'+escapeStudentHtml(record.device)+'</td><td>'+count+'/5</td><td class="student-score">'+(done?score:'--')+'</td><td class="'+cls+'">'+status+'</td><td>'+escapeStudentHtml(record.lastAt)+'</td></tr>';
   });
   html+='</tbody></table></div><div class="student-detail" id="studentDetailPanel"><div class="student-empty">点击上方学生记录，查看五个实训环节的逐项检测结果。</div></div>';
 }
 body.innerHTML=html;
 body.querySelectorAll('tr[data-student-key]').forEach(row=>row.addEventListener('click',function(event){
   if(event){event.preventDefault();event.stopPropagation();}
   openStudentDetail(this.getAttribute('data-student-key'));
 }));
 // 实时设备上报会重绘成绩表；保留当前选中学生并恢复其逐项得分详情。
 if(selectedStudentId && studentRecords.has(selectedStudentId)){
   openStudentDetail(selectedStudentId);
 }else{
   selectedStudentId='';
 }
}
function refreshStudentReportLive(changedRecord){
 const mask=document.getElementById('studentReportMask');
 if(!mask||!mask.classList.contains('show'))return;
 const body=document.getElementById('studentReportContent');
 if(!body)return;
 const rows=Array.from(studentRecords.values());
 const visibleRows=Array.from(body.querySelectorAll('tr[data-student-key]'));
 const rowKeys=new Set(visibleRows.map(row=>row.getAttribute('data-student-key')));
 if(rows.some(record=>!rowKeys.has(String(record.studentId)))||!body.querySelector('.student-report-table')){
  renderStudentReport();return;
 }
 const completed=rows.filter(record=>studentStepDefs.every(st=>!!record.steps[st.key]));
 const passed=completed.filter(record=>studentScore(record)>=60);
 const average=completed.length?Math.round(completed.reduce((sum,record)=>sum+studentScore(record),0)/completed.length):'--';
 const kpis=body.querySelectorAll('.student-kpi strong');
 if(kpis.length>=4){
  kpis[0].textContent=String(rows.length);
  kpis[1].textContent=String(completed.length);
  kpis[2].textContent=String(average);
  kpis[3].textContent=completed.length?Math.round(passed.length/completed.length*100)+'%':'--';
 }
 const targets=changedRecord?[changedRecord]:rows;
 targets.forEach(record=>{
  const row=visibleRows.find(item=>item.getAttribute('data-student-key')===String(record.studentId));
  if(!row)return;
  const count=studentStepDefs.filter(st=>!!record.steps[st.key]).length;
  const done=count===studentStepDefs.length,score=studentScore(record);
  row.cells[3].textContent=count+'/5';
  row.cells[4].textContent=done?String(score):'--';
  row.cells[5].textContent=done?(score>=60?'合格':'未合格'):'进行中';
  row.cells[5].className=done?(score>=60?'student-pass':'student-fail'):'student-pending';
  row.cells[6].textContent=String(record.lastAt||'');
 });
 if(selectedStudentId&&studentRecords.has(selectedStudentId))openStudentDetail(selectedStudentId);
}
function openStudentDetail(studentId){
 const key=String(studentId),record=studentRecords.get(key),panel=document.getElementById('studentDetailPanel');if(!record||!panel)return;
 const isNewSelection=selectedStudentId!==key;
 selectedStudentId=key;
 document.querySelectorAll('#studentReportContent tr[data-student-key]').forEach(row=>{
   row.classList.toggle('selected',row.getAttribute('data-student-key')===selectedStudentId);
   row.setAttribute('aria-selected',row.getAttribute('data-student-key')===selectedStudentId?'true':'false');
 });
 const score=studentScore(record),done=studentStepDefs.every(st=>!!record.steps[st.key]);
 let html='<div class="student-detail-title"><h3>'+escapeStudentHtml(record.name)+' · 学号 '+escapeStudentHtml(record.studentId)+'</h3><strong class="student-detail-total">'+(done?score+' 分':'测试进行中')+'</strong></div><div class="student-detail-grid">';
 studentStepDefs.forEach(st=>{
   const result=record.steps[st.key];
   html+='<div class="student-step-card"><b>'+st.label+'（20分）</b><span class="'+(result?(result.passed?'student-pass':'student-fail'):'student-pending')+'">'+(result?(result.passed?'通过':'未通过'):'待检测')+'</span><small>'+escapeStudentHtml(result?result.detail:'等待设备上报')+'</small></div>';
 });
 html+='</div><div class="student-detail-meta">设备：'+escapeStudentHtml(record.device)+'　首次记录：'+escapeStudentHtml(record.firstAt)+'　最近记录：'+escapeStudentHtml(record.lastAt)+'</div>';
 panel.innerHTML=html;
 if(isNewSelection){
   panel.classList.remove('detail-enter');
   void panel.offsetWidth;
   panel.classList.add('detail-enter');
 }
}
renderStudentOverview();

function drawLineChart(id,values,color){const c=document.getElementById(id),ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.strokeStyle='rgba(60,135,151,.25)';ctx.lineWidth=1;for(let y=20;y<h;y+=30){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}const max=Math.max(...values)+10,min=Math.min(...values)-10;ctx.beginPath();values.forEach((v,i)=>{const x=15+i*(w-30)/(values.length-1),y=h-18-(v-min)/(max-min)*(h-38);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.strokeStyle=color;ctx.lineWidth=3;ctx.shadowColor=color;ctx.shadowBlur=8;ctx.stroke();ctx.shadowBlur=0;values.forEach((v,i)=>{const x=15+i*(w-30)/(values.length-1),y=h-18-(v-min)/(max-min)*(h-38);ctx.beginPath();ctx.arc(x,y,3.5,0,Math.PI*2);ctx.fillStyle='#b9ffff';ctx.fill();});}
function drawBars(id,values){const c=document.getElementById(id),ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.font='10px Arial';values.forEach((v,i)=>{const bw=31,gap=23,x=12+i*(bw+gap),bh=v/100*(h-35),y=h-22-bh;ctx.fillStyle='#12bfd2';ctx.shadowColor='#10cddd';ctx.shadowBlur=7;ctx.fillRect(x,y,bw,bh);ctx.shadowBlur=0;ctx.fillStyle='#9edee5';ctx.fillText(v+'%',x,y-5);});}
drawLineChart('loadChart',[38,45,57,53,69,74,66,82,88,73,79],'#22dce8');
drawBars('effChart',[82,91,76,64,88,95,79]);
updateEquipmentCounters();
setInterval(()=>{const rpm=3200+Math.floor(Math.random()*45-22),load=66+Math.floor(Math.random()*6),temp=(36.3+Math.random()*.6).toFixed(1);document.getElementById('rpm').textContent=rpm;document.getElementById('load').textContent=load;document.getElementById('temp').textContent=temp;},1800);
</script>
<style>
/* ============ 数控仿真操作台 v3：照华中 HNC-8 真机面板 1:1 复刻 ============ */
#cncSim{position:fixed;inset:0;z-index:12060;display:none;background:#dfe4e7;font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif;color:#1b3550}
#cncSim.show{display:block}
#cncSim .cnc-wrap{position:absolute;inset:0 0 16px 0;display:flex;flex-direction:column;background:#dfe4e7}
/* 顶部标题条 + 主菜单页签（同一行，仿原图） */
#cncSim .cnc-titlebar{height:28px;flex:none;display:flex;align-items:center;gap:6px;padding:0 6px;background:linear-gradient(180deg,#eaf4fa,#cfe3ee);border-bottom:1px solid #9fb3bf}
#cncSim .cnc-logo{width:18px;height:18px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#7fd2f0,#1f6f96);border:1px solid #4d93b5;font:0/0 a;flex:none}
#cncSim .cnc-chip{font-size:11px;padding:2px 7px;border:1px solid #a9c2d0;background:#f8fbfd;border-radius:2px;color:#1f4b66;letter-spacing:.5px}
#cncSim .cnc-cno{font:700 10px/1 Consolas;background:#f3d34a;border:1px solid #c9a71c;color:#4a3c00;padding:3px 6px;border-radius:2px}
#cncSim .cnc-tabs{display:flex;align-items:center;gap:2px;margin-left:4px}
#cncSim .cnc-tab{font-size:11px;padding:3px 11px;border:1px solid #8fb4c9;background:linear-gradient(180deg,#f3f9fc,#d3e6f0);color:#1c4a63;cursor:pointer;border-radius:2px}
#cncSim .cnc-tab.active{background:linear-gradient(180deg,#3f93c0,#1d6b91);border-color:#17597b;color:#fff;font-weight:700}
#cncSim .cnc-clock{margin-left:auto;font:11px Consolas;color:#1f4b66}
#cncSim .cnc-x{width:20px;height:16px;border:1px solid #9fb3bf;background:linear-gradient(180deg,#fbfdfe,#dde8ee);color:#274b60;cursor:pointer;font-size:10px;line-height:1;padding:0}
#cncSim .cnc-x:hover{background:#e8f2f8}
#cncSim .cnc-body{flex:1;display:flex;gap:6px;padding:6px;min-height:0}
/* 左侧三维视口：白底 CAD 视图 + 机床按钮条（按钮在机床外面） */
#cncSim .cnc-stage{position:relative;flex:1;min-width:0;border:1px solid #9fb3bf;background:#f6f8f9;overflow:hidden;display:flex;flex-direction:column}
#cncSim .cnc-stage .tool-machine-scene{position:absolute!important;left:0!important;right:0!important;top:0!important;bottom:44px!important;height:auto!important;min-height:0!important;border:0!important;background:transparent!important}
#cncSim .cnc-stage .tool3d-axis-readout,#cncSim .cnc-stage .tool3d-axis-legend,#cncSim .cnc-stage .tool3d-hud{display:none!important}
#cncSim .cnc-stage-tip{position:absolute;z-index:5;left:8px;bottom:50px;font-size:10.5px;color:#456;background:rgba(255,255,255,.85);border:1px solid #b9c6cd;padding:4px 8px;border-radius:2px;pointer-events:none}
#cncSim .cnc-stage-tip b{color:#1a6f96}
#cncSim .cnc-alarmstrip.on ~ .cnc-stage-tip{display:none}
#cncSim .cnc-stage-tools{position:absolute;z-index:6;right:760px;top:10px;display:flex;gap:5px}
#cncSim .cnc-stage-btn{font-size:10.5px;padding:4px 8px;border:1px solid #9fb0b9;background:linear-gradient(180deg,#fff,#e9eff2);color:#245064;cursor:pointer;border-radius:2px}
#cncSim .cnc-stage-btn:hover{border-color:#2c7fb0;color:#0f5c80}
#cncSim .cnc-stage-state{position:absolute;z-index:5;left:8px;top:8px;font-size:10.5px;color:#2c4c5f;background:rgba(255,255,255,.85);border:1px solid #b9c6cd;padding:4px 8px;border-radius:2px}
/* 机床报警横幅（在外面，不在面板里） */
#cncSim .cnc-alarmstrip{position:absolute;z-index:8;left:0;right:0;bottom:44px;height:26px;display:none;align-items:center;gap:8px;padding:0 10px;font-size:12px;font-weight:700;color:#fff;background:linear-gradient(180deg,#e2544a,#bf3a2f)}
#cncSim .cnc-alarmstrip.on{display:flex}
#cncSim .cnc-alarmstrip.warn{background:linear-gradient(180deg,#f0b53c,#d18f14);color:#3b2a00}
/* 机床操作按钮条：循环启动 / 进给保持 / 停止 / 急停 / 主轴 / 冷却 / 刀库 */
#cncSim .cnc-btnstrip{position:absolute;z-index:7;left:0;right:0;bottom:0;height:44px;display:grid;grid-template-columns:repeat(8,1fr);gap:4px;padding:4px 6px;background:linear-gradient(180deg,#e6ebee,#cdd6db);border-top:1px solid #9fb3bf}
#cncSim .cnc-mbtn{font:700 11px/1.1 "Microsoft YaHei";border:1px solid #8d9ba3;border-radius:3px;background:linear-gradient(180deg,#fbfdfe,#e2e9ed);color:#23445a;cursor:pointer;box-shadow:0 1px 0 #fff inset}
#cncSim .cnc-mbtn:active{transform:translateY(1px)}
#cncSim .cnc-mbtn.start{background:linear-gradient(180deg,#5ec98d,#2f9e63);border-color:#24804f;color:#fff}
#cncSim .cnc-mbtn.hold{background:linear-gradient(180deg,#f7ca5f,#e0a41f);border-color:#c08812;color:#493200}
#cncSim .cnc-mbtn.stop{background:linear-gradient(180deg,#ec6a5e,#cd4235);border-color:#ad3328;color:#fff}
#cncSim .cnc-mbtn.emg{background:radial-gradient(circle at 50% 35%,#f2604f,#b3231a);border-color:#8d1a10;color:#fff;font-size:12px}
/* 右侧：数控面板 */
#cncSim .cnc-console{width:706px;flex:none;display:flex;flex-direction:column;background:#e8edf0;border:1px solid #8fa3ae;box-shadow:0 4px 14px rgba(20,40,55,.16);overflow:hidden}
#cncSim .cnc-mid{flex:1;display:flex;gap:0;min-height:0;background:#e8edf0}
#cncSim .cnc-left{flex:1;min-width:0;display:flex;flex-direction:column;background:#eaeef1;border-right:1px solid #9fb3bf;min-height:0}
/* 坐标大区 */
#cncSim .cnc-coord{flex:none;display:flex;background:#eaeef1;border-bottom:1px solid #b7c6cf}
#cncSim .cnc-coord-main{flex:1;min-width:0;padding:2px 8px 4px}
#cncSim .cnc-coord-title{font-size:12px;color:#14486b;padding:2px 0 1px}
#cncSim .cnc-coord-row{display:grid;grid-template-columns:16px 14px 1fr 20px;align-items:center;gap:2px;padding:0}
#cncSim .cnc-coord-row s{text-decoration:none;width:13px;height:13px;border-radius:50%;border:1.5px solid #3a5a70;position:relative;display:inline-block}
#cncSim .cnc-coord-row s:before,#cncSim .cnc-coord-row s:after{content:'';position:absolute;background:#3a5a70}
#cncSim .cnc-coord-row s:before{left:5px;top:1px;width:1.5px;height:9px}
#cncSim .cnc-coord-row s:after{top:5px;left:1px;height:1.5px;width:9px}
#cncSim .cnc-coord-row i{font-style:normal;font:700 12px/1 Consolas;color:#14395c}
#cncSim .cnc-coord-row b{font:700 25px/1.2 Consolas,"Segoe UI";color:#0f3355;text-align:right;letter-spacing:.5px;font-variant-numeric:tabular-nums}
#cncSim .cnc-coord-row b.neg{color:#c0392b}
#cncSim .cnc-coord-row em{font-style:normal;font-size:9.5px;color:#5b7484}
/* 坐标右侧信息列 */
#cncSim .cnc-scrcol{width:196px;flex:none;border-left:1px solid #b7c6cf;padding:2px 5px 3px;font-size:9.5px;color:#2b4b63;background:#eaeef1}
#cncSim .cnc-ctabs{display:flex;gap:2px;margin-bottom:2px}
#cncSim .cnc-ctab{font-size:10px;padding:2px 7px;border:1px solid #8fb4c9;background:linear-gradient(180deg,#f3f9fc,#d3e6f0);color:#1c4a63;cursor:pointer}
#cncSim .cnc-ctab.active{background:linear-gradient(180deg,#3f93c0,#1d6b91);border-color:#17597b;color:#fff;font-weight:700}
#cncSim .cnc-mini{display:grid;grid-template-columns:10px 1fr;gap:0 4px;padding:0 0 2px}
#cncSim .cnc-mini span{font:700 9.5px/1.5 Consolas;color:#2b4b63}
#cncSim .cnc-mini b{font:700 10.5px/1.5 Consolas;color:#0f3355;text-align:right}
#cncSim .cnc-detail{border-top:1px solid #c6d3da;padding-top:2px;line-height:1.45}
#cncSim .cnc-detail div{display:flex;justify-content:space-between;gap:4px;white-space:nowrap}
#cncSim .cnc-detail b{color:#0f3355;font:700 9.5px Consolas}
/* 程序名 + 程序表 */
#cncSim .cnc-progname{height:20px;flex:none;display:flex;align-items:center;gap:6px;padding:0 6px;background:#ffe680;border-bottom:1px solid #cbb64a;font-size:10.5px;color:#14395c}
#cncSim .cnc-progname b{font-weight:700}
#cncSim .cnc-progname span{margin-left:auto;font:10px Consolas;color:#14395c}
#cncSim .cnc-pane{flex:1;display:flex;flex-direction:column;min-height:0;background:#eef1f3}
#cncSim .cnc-prog{flex:1;display:flex;flex-direction:column;min-height:0}
#cncSim .cnc-prog-lines{flex:1;overflow:auto;font:12px/21px Consolas,monospace;color:#123;padding:0;background:#eef1f3 repeating-linear-gradient(180deg,transparent 0 20px,rgba(20,60,90,.10) 20px 21px)}
#cncSim .cnc-line{display:flex;gap:8px;height:21px;padding:0 6px;cursor:pointer;white-space:pre}
#cncSim .cnc-line span{color:#6d8797;min-width:30px;text-align:right}
#cncSim .cnc-line.cur{background:#bfe3f7;box-shadow:inset 2px 0 0 #1d6b91}
#cncSim .cnc-inputline{height:22px;flex:none;display:flex;align-items:center;gap:6px;padding:0 6px;border-top:1px solid #b7c6cf;background:#e2e8ec;font:12px Consolas;color:#0f3355}
#cncSim .cnc-inputline span{font:700 9px/1 "Microsoft YaHei";background:#1d6b91;color:#fff;padding:2px 5px;border-radius:2px}
#cncSim .cnc-inputline i{margin-left:auto;font-style:normal;font-size:9.5px;color:#5b7484}
#cncSim .cnc-info{flex:1;display:none;flex-direction:column;padding:6px 8px;overflow:auto;font-size:11px;color:#2b4b63}
#cncSim .cnc-info-title{font-weight:700;color:#14486b;padding-bottom:3px;border-bottom:1px solid #b7c6cf;margin-bottom:3px}
#cncSim .cnc-info-row{display:flex;justify-content:space-between;gap:8px;padding:2px 0;border-bottom:1px dotted #c6d3da}
#cncSim .cnc-info-row b{color:#0f3355}
/* 屏幕底部功能键行（选择程序…） */
#cncSim .cnc-fkeys{flex:none;display:grid;grid-template-columns:repeat(8,1fr);gap:3px;padding:3px 4px;background:#dfe6ea;border-top:1px solid #b7c6cf}
#cncSim .cnc-fbtn{height:30px;font:700 9.5px/1.1 "Microsoft YaHei";border:1px solid #94a7b2;background:linear-gradient(180deg,#fdfefe,#dde6ea);color:#1d4156;cursor:pointer;border-radius:2px;padding:0}
#cncSim .cnc-fbtn:hover{background:linear-gradient(180deg,#fff,#cfdde5)}
#cncSim .cnc-blankrow{flex:none;display:grid;grid-template-columns:repeat(8,1fr);gap:3px;padding:2px 4px 4px;background:#dfe6ea}
#cncSim .cnc-blankrow b{height:14px;border:1px solid #b0bfc7;background:linear-gradient(180deg,#fff,#e7eef2);border-radius:1px}
/* 右侧键盘区 */
#cncSim .cnc-right{width:252px;flex:none;display:flex;flex-direction:column;background:#e4eaee;min-height:0}
#cncSim .cnc-pad{padding:5px 4px 0;display:flex;flex-direction:column;gap:3px}
#cncSim .cnc-padrow{display:grid;grid-template-columns:repeat(7,1fr);gap:3px}
#cncSim .cnc-key{height:29px;font:700 11px/1 Consolas,"Microsoft YaHei";border:1px solid #93a5b0;background:linear-gradient(180deg,#fdfefe,#dde6ea);color:#17324a;cursor:pointer;border-radius:2px;padding:0}
#cncSim .cnc-key small{font:700 7px/1 "Microsoft YaHei";display:block;color:#5b7484}
#cncSim .cnc-key.on{background:linear-gradient(180deg,#3f93c0,#1d6b91);color:#fff;border-color:#17597b}
#cncSim .cnc-key.yel{background:linear-gradient(180deg,#ffe479,#e9be2c);border-color:#c39f17;color:#3f3200}
#cncSim .cnc-key.blank{visibility:hidden}
#cncSim .cnc-arrow{padding:3px 4px 0}
#cncSim .cnc-arrowgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:3px}
#cncSim .cnc-blue{display:grid;grid-template-columns:repeat(3,1fr);gap:3px;padding:4px}
#cncSim .cnc-bkey{height:30px;font:700 10px/1.1 "Microsoft YaHei";border:1px solid #1c6288;background:linear-gradient(180deg,#3f9cc4,#1d6b91);color:#fff;cursor:pointer;border-radius:2px}
#cncSim .cnc-bkey:hover{filter:brightness(1.06)}
#cncSim .cnc-side{flex:1;margin:4px;border:1px solid #b7c6cf;background:#eef2f4;padding:3px 5px;font-size:9.5px;color:#4b6577;overflow:hidden}
#cncSim .cnc-side .row{display:flex;justify-content:space-between;gap:4px;padding:1px 0;border-bottom:1px dotted #cfdae1}
#cncSim .cnc-side .row b{color:#0f3355;font-weight:700;max-width:118px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#cncSim .cnc-side .row.bad b{color:#c0392b}
#cncSim .cnc-ovr{padding:0 5px 5px;display:flex;flex-direction:column;gap:3px}
#cncSim .cnc-ovr-row{display:grid;grid-template-columns:42px 1fr 34px;align-items:center;gap:5px;font-size:9.5px;color:#2b4b63}
#cncSim .cnc-ovr-row b{font:700 10px Consolas;color:#0f3355;text-align:right}
#cncSim .cnc-ovr-row input[type=range]{width:100%;height:12px;accent-color:#1d6b91}
/* 底部状态条 */
#cncSim .cnc-console-bar{height:22px;flex:none;display:flex;align-items:center;padding:0 8px;background:#dfe6ea;border-top:1px solid #9fb3bf;font-size:10.5px;color:#245064}
#cncSim .cnc-console-bar.bad{background:linear-gradient(180deg,#e2544a,#bf3a2f);color:#fff;font-weight:700}
/* ===== 浮动窗口外观（照真机：面板是浮在机床画面上的一个窗口） ===== */
#cncSim{background:#f1f4f6}
#cncSim .cnc-wrap{position:absolute;inset:2.4% 1.8% 4.2% 1.8%;background:transparent;border:0;box-shadow:none;overflow:visible}
#cncSim .cnc-stage{border:0!important;border-radius:0;box-shadow:none!important;background:transparent!important}
#cncSim .cnc-console{border:1px solid #6f8794!important;border-radius:3px;box-shadow:0 14px 36px rgba(0,0,0,.42)}
/* 面板整体缩小约 16%，接近真机窗口里的比例 */
#cncSim .cnc-console{position:absolute;right:14px;top:22px;width:726px;height:492px;zoom:1;z-index:12}
#cncSim .cnc-right{width:278px;flex:none}
#cncSim .cnc-side{display:none}
#cncSim .cnc-body{position:relative;display:block;padding:6px}
#cncSim .cnc-stage{position:absolute;left:0;right:0;top:0;bottom:0;width:auto;z-index:2;overflow:hidden}
/* 声音开关 */
#cncSim .cnc-snd{height:18px;padding:0 7px;margin-left:6px;border:1px solid #9fb3bf;background:linear-gradient(180deg,#fbfdfe,#dde8ee);color:#274b60;font-size:10px;cursor:pointer;border-radius:2px;white-space:nowrap}
#cncSim .cnc-snd.off{color:#8b99a3;background:#e7edf0}
/* 报警灯状态提示（面板里，跟灯同步） */
#cncSim .cnc-lamp{display:inline-flex;align-items:center;gap:4px;margin-left:6px;font-size:10px;color:#2b4b63}
#cncSim .cnc-lamp i{width:9px;height:9px;border-radius:50%;background:#5b7484;box-shadow:none;display:inline-block}
#cncSim .cnc-lamp.amber i{background:#f0b53c;box-shadow:0 0 6px #f0b53c}
#cncSim .cnc-lamp.red i{background:#e2544a;box-shadow:0 0 8px #ff6a5c;animation:cncLamp .5s steps(1) infinite}
@keyframes cncLamp{0%,49%{opacity:1}50%,100%{opacity:.25}}
/* ===== 机床刀具选择窗口（照真机「机床刀具」窗口） ===== */
#cncSim .cnc-dlg{position:absolute;z-index:40;left:50%;top:50%;transform:translate(-50%,-50%);width:600px;background:#eef2f4;border:1px solid #7d909c;box-shadow:0 16px 40px rgba(0,0,0,.35);display:none;flex-direction:column;font-size:11px;color:#26414f}
#cncSim .cnc-dlg.on{display:flex}
#cncSim .cnc-dlg-head{height:24px;display:flex;align-items:center;gap:6px;padding:0 4px 0 8px;background:linear-gradient(180deg,#e7f1f7,#cfdfe9);border-bottom:1px solid #9fb3bf;font-weight:700;color:#1e4a63}
#cncSim .cnc-dlg-head button{margin-left:auto;width:20px;height:16px;border:1px solid #9fb3bf;background:#fbfdfe;color:#274b60;cursor:pointer;font-size:10px;line-height:1}
#cncSim .cnc-dlg-body{display:flex;gap:8px;padding:8px;min-height:0}
#cncSim .cnc-dlg-list{width:212px;flex:none;border:1px solid #a9bcc8;background:#fff;overflow:auto;max-height:250px}
#cncSim .cnc-dlg-list .th,#cncSim .cnc-dlg-list .tr{display:grid;grid-template-columns:44px 1fr 42px;gap:2px;padding:2px 4px;font-size:10.5px}
#cncSim .cnc-dlg-list .th{background:linear-gradient(180deg,#f3f8fb,#dbe9f2);border-bottom:1px solid #b7c6cf;color:#1e4a63;font-weight:700;position:sticky;top:0}
#cncSim .cnc-dlg-list .tr{cursor:pointer;border-bottom:1px dotted #dfe8ed}
#cncSim .cnc-dlg-list .tr:hover{background:#eef7fd}
#cncSim .cnc-dlg-list .tr.sel{background:#cfe7fb;outline:1px solid #79b3d8;outline-offset:-1px;font-weight:700}
#cncSim .cnc-dlg-list .tr.cur b{color:#1d6b91}
#cncSim .cnc-dlg-prev{flex:1;min-width:0;border:1px solid #a9bcc8;background:#fff;padding:6px 8px;display:flex;flex-direction:column;gap:4px}
#cncSim .cnc-dlg-prev .nm{font-weight:700;color:#14395c}
#cncSim .cnc-dlg-prev .pic{flex:1;display:flex;align-items:center;justify-content:center;background:radial-gradient(ellipse at 50% 40%,#fbfdfe,#e6edf1);border:1px solid #dbe5ea;min-height:132px}
#cncSim .cnc-dlg-prev .pic svg{height:150px;width:auto}
#cncSim .cnc-dlg-prev .kv{display:grid;grid-template-columns:auto 1fr;gap:1px 8px;font-size:10.5px;color:#40606f}
#cncSim .cnc-dlg-prev .kv b{color:#0f3355;font-family:Consolas}
#cncSim .cnc-dlg-foot{display:flex;align-items:center;gap:6px;padding:6px 8px;border-top:1px solid #b7c6cf;background:#e7edf0}
#cncSim .cnc-dlg-foot span{margin-right:auto;font-size:10px;color:#5b7484}
#cncSim .cnc-dlg-foot button{min-width:74px;height:24px;border:1px solid #8fb4c9;background:linear-gradient(180deg,#f3f9fc,#d3e6f0);color:#1c4a63;cursor:pointer;font-size:11px}
#cncSim .cnc-dlg-foot button.pri{background:linear-gradient(180deg,#3f93c0,#1d6b91);border-color:#17597b;color:#fff;font-weight:700}
/* ===== 点击机床操作面板弹出的快捷操作卡 ===== */
#cncSim .cnc-quick{position:absolute;z-index:30;left:14px;bottom:56px;width:206px;background:rgba(246,249,251,.97);border:1px solid #7d909c;box-shadow:0 10px 26px rgba(0,0,0,.28);display:none;flex-direction:column}
#cncSim .cnc-quick.on{display:flex}
#cncSim .cnc-quick .qh{height:22px;display:flex;align-items:center;padding:0 6px;background:linear-gradient(180deg,#e7f1f7,#cfdfe9);border-bottom:1px solid #9fb3bf;font-size:10.5px;font-weight:700;color:#1e4a63}
#cncSim .cnc-quick .qh button{margin-left:auto;width:18px;height:14px;border:1px solid #9fb3bf;background:#fbfdfe;font-size:9px;line-height:1;cursor:pointer;color:#274b60}
#cncSim .cnc-quick .qb{padding:5px;display:grid;grid-template-columns:1fr 1fr;gap:4px}
#cncSim .cnc-quick .qb button{height:26px;font-size:10.5px;border:1px solid #8d9ba3;background:linear-gradient(180deg,#fbfdfe,#e2e9ed);color:#23445a;cursor:pointer}
#cncSim .cnc-quick .qb button.wide{grid-column:1/-1}
#cncSim .cnc-quick .qb button.danger{background:linear-gradient(180deg,#ec6a5e,#cd4235);color:#fff;border-color:#ad3328}
#studentPracticalPanel .student-drawing-choice{height:34px;border:1px solid #8eafc1;border-radius:5px;background:linear-gradient(180deg,#fff,#e5f0f6);color:#204d65;font-weight:700;cursor:pointer}
#studentPracticalPanel .student-drawing-choice.active{background:#246f96;color:#fff;border-color:#185a7c;box-shadow:0 0 0 2px #c5e0ef}
#studentPracticalPanel #studentDrawingViewer button{padding:5px 10px;border:1px solid #9db8c7;border-radius:4px;background:#f4f8fa;color:#23495e;cursor:pointer}
 #studentPracticalPanel #studentDrawingImage:hover{filter:brightness(.98)}
 #studentDrawingFullscreen button{border:1px solid #9db8c7;border-radius:5px;background:#f4f8fa;color:#23495e;cursor:pointer;font-weight:600}
 @media(max-width:700px){#studentPracticalPanel{left:8px!important;top:8px!important;width:calc(100vw - 16px)!important;max-height:calc(100vh - 16px)!important}#studentDrawingFullscreen{padding:8px!important}}
</style>
<div id="cncSim" aria-hidden="true">
  <div class="cnc-wrap">
    <div class="cnc-titlebar">
      <span class="cnc-logo"></span>
      <span class="cnc-chip" id="cncModeChip">手轮</span>
      <span class="cnc-cno">CNO</span>
      <div class="cnc-tabs">
        <button type="button" class="cnc-tab" onclick="openStudentPracticalPanel()">学生实训 / 自检</button>
        <button class="cnc-tab active" data-tab="program">加工</button>
        <button class="cnc-tab" data-tab="set">设置</button>
        <button class="cnc-tab" data-tab="program2">程序</button>
        <button class="cnc-tab" data-tab="diag">诊断</button>
        <button class="cnc-tab" data-tab="maint">维护</button>
      </div>
      <button class="cnc-snd" id="cncSndBtn" title="报警提示音开关">🔊 声音</button>
      <span class="cnc-clock" id="cncClock">--:--:--</span>
      <button class="cnc-x" id="cncCloseBtn" title="退出仿真">✕</button>
    </div>
    <div class="cnc-body">
      <div class="cnc-stage" id="cncSimStage">
        <div class="cnc-alarmstrip" id="cncAlarmStrip"><span id="cncAlarmStripText">机床报警</span></div>
        <div class="cnc-stage-state" id="cncStageState">防护门：关闭　主轴：停止</div>
        <div class="cnc-stage-tools">
          <button class="cnc-stage-btn" id="cncDoorBtn">开防护门</button>
          <button class="cnc-stage-btn" id="cncClampBtn">夹紧工件</button>
          <button class="cnc-stage-btn" id="cncGuardBtn">隐藏外罩</button>
          <button class="cnc-stage-btn" id="cncPinBtn">视角复位</button>
        </div>
        <div class="cnc-stage-tip">左键拖动旋转 · 滚轮缩放 · <b>点击机床外壳（防护门）开门 / 关门</b> · <b>点右侧操作面板弹出操作卡</b></div>
        <div class="cnc-btnstrip" id="cncBtnStrip"></div>
      </div>
      <div class="cnc-console">
        <div class="cnc-mid">
          <div class="cnc-left">
            <div class="cnc-coord" id="cncCoordMode">
              <div class="cnc-coord-main">
                <div class="cnc-coord-title">机床实际</div>
                <div class="cnc-coord-row"><s></s><i>X</i><b id="cncX">0.000</b><em>mm</em></div>
                <div class="cnc-coord-row"><s></s><i>Y</i><b id="cncY">0.000</b><em>mm</em></div>
                <div class="cnc-coord-row"><s></s><i>Z</i><b id="cncZ">20.000</b><em>mm</em></div>
                <div class="cnc-coord-row"><s></s><i>A</i><b id="cncA">0.000</b><em>mm</em></div>
              </div>
              <div class="cnc-scrcol">
                <div class="cnc-ctabs">
                  <button class="cnc-ctab active" data-coord="actual">机床实际</button>
                  <button class="cnc-ctab" data-coord="cmd">机床指令</button>
                </div>
                <div class="cnc-mini">
                  <span>X</span><b id="cncMX">0.000</b><span>Y</span><b id="cncMY">0.000</b>
                  <span>Z</span><b id="cncMZ">0.000</b><span>A</span><b id="cncMA">0.000</b>
                </div>
                <div class="cnc-detail">
                  <div><span>T <b id="cncT">001</b></span><span>G49 H<b id="cncH">1</b></span></div>
                  <div><span>G<b id="cncG">40</b> D<b id="cncD">1</b></span><span id="cncUnit">mm</span></div>
                  <div><span>F</span><b id="cncF">0.000</b><span>mm/min</span></div>
                  <div><span>倍率</span><b id="cncFovr2">100%</b><span id="cncSovr2">100%</span></div>
                  <div><span>S</span><b id="cncS">0</b><span>r/min</span></div>
                </div>
              </div>
            </div>
            <div class="cnc-progname"><span>程序名: <b id="cncProgName">/O0001</b></span><span id="cncProgState">0/13</span></div>
            <div class="cnc-pane" id="cncPane">
              <div class="cnc-prog" id="cncProgView">
                <div class="cnc-prog-lines" id="cncProgLines"></div>
                <div class="cnc-inputline"><span>MDI</span><b id="cncBuf">▊</b><i id="cncCmdHint">录入指令后回车执行</i></div>
              </div>
              <div class="cnc-info" id="cncInfoView"></div>
            </div>
            <div class="cnc-fkeys" id="cncFuncGrid"></div>
            <div class="cnc-blankrow" id="cncBlankRow"></div>
          </div>
          <div class="cnc-right">
            <div class="cnc-pad" id="cncPad"></div>
            <div class="cnc-arrow" id="cncArrowPad"></div>
            <div class="cnc-blue" id="cncBlueKeys"></div>
            <div class="cnc-side" id="cncSide">
              <div class="row"><span>运行方式</span><b id="stMode">JOG</b></div>
              <div class="row"><span>循环状态</span><b id="stCycle">待机</b></div>
              <div class="row"><span>当前程序段</span><b id="stLine">N10</b></div>
              <div class="row"><span>主轴转速</span><b id="stSp">0 rpm</b></div>
              <div class="row"><span>进给速度</span><b id="stFeed">0 mm/min</b></div>
              <div class="row"><span>当前刀具</span><b id="stTool">T01</b></div>
              <div class="row"><span>安全门</span><b id="stDoor">关闭</b></div>
              <div class="row" data-bad="1"><span>报警信息</span><b id="stAlarm">无</b></div>
            </div>
            <div class="cnc-ovr">
              <div class="cnc-ovr-row"><label>进给倍率</label><input type="range" id="cncFeedOvr" min="0" max="150" step="10" value="100"><b id="cncFeedOvrV">100%</b></div>
              <div class="cnc-ovr-row"><label>主轴倍率</label><input type="range" id="cncSpOvr" min="50" max="120" step="10" value="100"><b id="cncSpOvrV">100%</b></div>
            </div>
          </div>
        </div>
        <div class="cnc-console-bar" id="cncAlarmBar">状态：待机</div>
      </div>
    </div>
    <div id="studentPracticalPanel" style="display:none;position:absolute;z-index:30;top:38px;left:12px;width:min(820px,calc(100vw - 24px));max-height:calc(100vh - 32px);overflow:auto;background:#f7fbff;border:1px solid #6b9fba;border-radius:10px;box-shadow:0 12px 40px #17384c55;padding:16px;color:#18384b">
      <div id="studentPracticalPanelDrag" style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin:-4px -4px 8px;padding:8px 6px;border-bottom:1px solid #c7dce8;cursor:move;touch-action:none;user-select:none"><b>学生实操任务与自我检测 <span style="font-size:10px;font-weight:400;color:#668092">· 按住此处拖动</span></b><button type="button" onclick="closeStudentPracticalPanel()" style="cursor:pointer;touch-action:manipulation">关闭</button></div>
      <div style="margin:10px 0 8px;padding:10px;background:#eaf3f8;border:1px solid #c6dce8;border-radius:7px">
        <div style="font-weight:700;font-size:13px;margin-bottom:8px;color:#23495e">考核图纸</div>
        <button type="button" onclick="openStudentDrawingPicker()" style="padding:7px 15px;border:1px solid #6d9db7;border-radius:5px;background:linear-gradient(180deg,#fff,#dcecf5);color:#174c69;font-weight:700;cursor:pointer">▧ 查看图纸</button>
        <span style="font-size:11px;color:#607887;margin-left:8px">01—05 共五张考核图纸</span>
      </div>
      <div id="studentDrawingPicker" style="display:none;margin:8px 0 12px;padding:10px;border:1px solid #b9d1df;border-radius:7px;background:#fff">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:9px"><b style="font-size:12px;color:#23495e">选择考核图纸</b><button type="button" onclick="closeStudentDrawingPicker()" style="padding:3px 8px;cursor:pointer">收起</button></div>
        <div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px">
          <button class="student-drawing-choice" type="button" onclick="showStudentDrawing(0)">01</button>
          <button class="student-drawing-choice" type="button" onclick="showStudentDrawing(1)">02</button>
          <button class="student-drawing-choice" type="button" onclick="showStudentDrawing(2)">03</button>
          <button class="student-drawing-choice" type="button" onclick="showStudentDrawing(3)">04</button>
          <button class="student-drawing-choice" type="button" onclick="showStudentDrawing(4)">05</button>
        </div>
        <div id="studentDrawingViewer" style="display:none;flex-direction:column;gap:7px;margin-top:10px">
          <div id="studentDrawingTitle" style="font-size:12px;font-weight:700;color:#23495e"></div>
          <div style="height:min(68vh,680px);min-height:320px;overflow:auto;border:1px solid #d5e0e6;background:#eef2f5;text-align:center;display:flex;align-items:flex-start;justify-content:center">
            <img id="studentDrawingImage" alt="考核图纸（点击放大全屏查看）" onclick="openStudentDrawingFullscreen()" title="点击放大全屏查看" style="display:block;width:100%;max-width:100%;height:auto;margin:0 auto;transform-origin:center center;cursor:zoom-in">
          </div>
          <div style="display:flex;justify-content:flex-end;gap:6px">
            <button type="button" onclick="zoomStudentDrawing(1.2)">放大</button>
            <button type="button" onclick="zoomStudentDrawing(0.83)">缩小</button>
            <button type="button" onclick="resetStudentDrawingZoom()">适应窗口</button>
          </div>
        </div>
      </div>
      <div id="studentDrawingFullscreen" onclick="if(event.target===this)closeStudentDrawingFullscreen()" style="display:none;position:fixed;inset:0;z-index:100000;background:rgba(5,14,22,.94);padding:16px;box-sizing:border-box;flex-direction:column;gap:10px">
        <div style="display:flex;align-items:center;justify-content:space-between;color:#fff;flex:0 0 auto"><b id="studentDrawingFullscreenTitle" style="font-size:16px">考核图纸</b><button type="button" onclick="closeStudentDrawingFullscreen()" style="padding:8px 18px">关闭全屏</button></div>
        <div id="studentDrawingFullscreenStage" style="flex:1;min-height:0;overflow:auto;display:flex;align-items:center;justify-content:center;background:#e9eef2;border-radius:6px"><img id="studentDrawingFullscreenImage" alt="放大考核图纸" style="display:block;width:auto;height:auto;max-width:100%;max-height:100%;object-fit:contain;transform-origin:center center"></div>
        <div style="display:flex;justify-content:center;gap:10px;flex:0 0 auto"><button type="button" onclick="zoomStudentDrawingFullscreen(1.2)">放大</button><button type="button" onclick="zoomStudentDrawingFullscreen(.83)">缩小</button><button type="button" onclick="resetStudentDrawingFullscreen()">适应屏幕</button></div>
      </div>
      <div id="studentPracticalTaskMeta" style="margin:12px 0;padding:9px;background:#eaf3f8">读取当前任务…</div>
      <div id="studentPracticalSteps"></div>
      <div style="display:flex;gap:8px;margin-top:12px"><button onclick="refreshStudentPracticalPanel()">刷新自检状态</button><button onclick="submitStudentPracticalNow()">提交实操记录</button></div>
      <p style="font-size:11px;line-height:1.7;color:#526b7a">按流程在数控操作台完成夹紧工件、装刀、门锁检查和程序加工。当前数控操作台自动采集的是仿真操作证据，会明确标记“仿真”，不等同于真实机床传感器数据；接入真实设备网关后，教师端可同时接收真实设备事件。五项证据齐全后自动弹出学号提交窗口。</p>
    </div>
    <!-- 点击机床操作面板后出现的快捷操作卡 -->
    <div class="cnc-quick" id="cncQuick">
      <div class="qh"><span>机床操作面板</span><button id="cncQuickClose">✕</button></div>
      <div class="qb">
        <button data-q="cycleStart">循环启动</button>
        <button data-q="hold">进给保持</button>
        <button data-q="stop">停止</button>
        <button data-q="emg" class="danger">急停</button>
        <button data-q="door">开门/关门</button>
        <button data-q="tool">选择刀具</button>
        <button data-q="spindle" class="wide">主轴 正转 / 停止</button>
        <button data-q="warn">碰撞预警 试响</button>
        <button data-q="alarm" class="danger">报警 试响</button>
      </div>
    </div>
    <!-- 机床刀具（照真机窗口） -->
    <div class="cnc-dlg" id="cncToolDlg">
      <div class="cnc-dlg-head"><span>机床刀具</span><button id="cncToolDlgX">✕</button></div>
      <div class="cnc-dlg-body">
        <div class="cnc-dlg-list" id="cncToolList"></div>
        <div class="cnc-dlg-prev">
          <div class="nm" id="cncToolNm">T01 平底立铣刀 Φ10</div>
          <div class="pic" id="cncToolPic"></div>
          <div class="kv" id="cncToolKv"></div>
        </div>
      </div>
      <div class="cnc-dlg-foot">
        <span id="cncToolHint">选中刀具 → 装入主轴</span>
        <button id="cncToolClr">清除</button>
        <button id="cncToolEdit">编辑</button>
        <button class="pri" id="cncToolLoad">装入主轴</button>
        <button id="cncToolExit">离开</button>
      </div>
    </div>
  </div>
</div>

<script>
(function(){
  'use strict';
  var $=function(id){return document.getElementById(id);};
  var LIM={x:[-80,80],y:[-60,60],z:[-40,30]};
  var PROG=[
    {n:'N10',t:'G54 G90 G17 G40 G49 G80'},
    {n:'N20',t:'T01 M06'},
    {n:'N30',t:'S3000 M03'},
    {n:'N40',t:'G00 X0 Y0 Z20'},
    {n:'N50',t:'G00 X5 Y0'},
    {n:'N60',t:'G01 Z2 F200'},
    {n:'N70',t:'G01 Z-4.5 F120'},
    {n:'N80',t:'G02 X5 Y0 I-5 J0 F300'},
    {n:'N90',t:'G00 Z20'},
    {n:'N100',t:'M30'}
  ];
  var S={mode:'jog',axis:'x',step:0,feedOvr:100,spOvr:100,rapid:false,unit:'mm',clamped:false,
    pos:{x:0,y:0,z:20,a:0},cmd:{x:0,y:0,z:0,a:0},
    spindle:false,rpm:0,coolant:false,door:false,guard:true,
    running:false,paused:false,line:0,tab:'program',buf:'',alarm:'',emg:false,
    tool:'T01',insert:true,coordMode:'actual',warn:'',toolKind:'flat'};
  var motion=null,rafId=0,lastRender=0,padTimer=null,clockTimer=null,loopOn=false;

  function emitTrainingEvidence(step,action,passed,detail){
    try{window.dispatchEvent(new CustomEvent('cnc-sim-training-evidence',{detail:{step:step,action:action,passed:!!passed,detail:detail,source:'simulation'}}));}catch(e){}
  }
  function f(v){return (S.unit==='inch'?v/25.4:v).toFixed(3);}
  function modeText(){
    return {auto:'AUTO 自动',mdi:'MDI 录入',jog:'JOG 手动',handle:'HANDLE 手轮',ref:'REF 回零',single:'SBL 单段'}[S.mode]||'JOG 手动';
  }
  function modeChip(){
    return {auto:'自动',mdi:'录入',jog:'点动',handle:'手轮',ref:'回零',single:'单段'}[S.mode]||'点动';
  }
  function toast2(msg){ if(typeof window.toast==='function'){window.toast(msg);} }

  // ================= 刀库（照真机「机床刀具」窗口） =================
  var TOOLS=[
    {n:'T01',name:'平底立铣刀',type:'flat',dia:10,sp:3000,feed:300},
    {n:'T02',name:'球头铣刀',type:'ball',dia:8,sp:4000,feed:220},
    {n:'T03',name:'90°倒角刀',type:'chamfer',dia:12,sp:2500,feed:180},
    {n:'T04',name:'中心钻',type:'drill',dia:4,sp:1800,feed:120},
    {n:'T05',name:'面铣刀',type:'face',dia:50,sp:1200,feed:400},
    {n:'T06',name:'平底立铣刀',type:'flat',dia:6,sp:5000,feed:180},
    {n:'T07',name:'球头铣刀',type:'ball',dia:4,sp:6000,feed:150},
    {n:'T08',name:'钻头',type:'drill',dia:8,sp:1500,feed:100}
  ];
  function toolByNo(n){for(var i=0;i<TOOLS.length;i++){if(TOOLS[i].n===n)return TOOLS[i];}return TOOLS[0];}
  function toolNoOf(t){if(!t)return 'T00';var m=/T0*(\d+)/i.exec(String(t));return m?('T'+('0'+m[1]).slice(-2)):'T00';}
  var toolSel='T01';

  // ================= 报警 / 预警提示音（WebAudio 合成，无需音频文件） =================
  var AC=null,sndOn=(localStorage.getItem('cncSnd')!=='0'),sndTimer=null,sndMode='';
  function acCtx(){
    if(!AC){try{AC=new (window.AudioContext||window.webkitAudioContext)();}catch(e){AC=null;}}
    if(AC&&AC.state==='suspended'){try{AC.resume();}catch(e){}}
    return AC;
  }
  function tone(freq,dur,when,vol,type){
    var c=acCtx();if(!c||!sndOn)return;
    try{
      var t0=c.currentTime+(when||0),o=c.createOscillator(),g=c.createGain();
      o.type=type||'square';o.frequency.value=freq;
      g.gain.setValueAtTime(0.0001,t0);
      g.gain.exponentialRampToValueAtTime(vol||0.14,t0+0.012);
      g.gain.exponentialRampToValueAtTime(0.0001,t0+dur);
      o.connect(g);g.connect(c.destination);o.start(t0);o.stop(t0+dur+0.03);
    }catch(e){}
  }
  // 真机报警蜂鸣：1.7kHz 方波 + 3.4kHz 泛音，三短一停（工业蜂鸣器味道）
  function sndAlarmBeat(){
    for(var i=0;i<3;i++){
      tone(1720,.115,i*.175,.20,'square');
      tone(3450,.115,i*.175,.055,'square');
      tone(640,.115,i*.175,.05,'square');
    }
  }
  // 预警：两声短促提示
  function sndWarnBeat(){tone(1180,.09,0,.12,'square');tone(940,.09,.15,.12,'square');}
  // 碰撞/撞刀：低频撞击 + 短促蜂鸣
  function sndCrashBeat(){tone(190,.22,0,.22,'sawtooth');tone(95,.32,.02,.18,'triangle');tone(1500,.10,.26,.13,'square');}
  function stopSnd(){if(sndTimer){clearInterval(sndTimer);sndTimer=null;}sndMode='';}
  // 只有真正的安全事故才响：急停/超程报警=连续报警音，刀具快撞工件=一次预警音；开关门、进给保持不响
  function soundState(){return (S.emg||S.alarm)?'alarm':(S.warn?'warn':'');}
  function setSnd(mode){
    if(mode===sndMode)return;
    stopSnd();
    if(!sndOn||!mode)return;
    sndMode=mode;
    if(mode==='alarm'){sndAlarmBeat();sndTimer=setInterval(sndAlarmBeat,900);}
    else if(mode==='warn'){sndWarnBeat();sndTimer=setInterval(sndWarnBeat,3000);}
  }
  function sndBtnPaint(){
    var b=$('cncSndBtn');if(!b)return;
    b.textContent=sndOn?'🔊 声音':'🔇 静音';
    b.classList.toggle('off',!sndOn);
  }
  function toggleSnd(){
    sndOn=!sndOn;
    try{localStorage.setItem('cncSnd',sndOn?'1':'0');}catch(e){}
    stopSnd();sndBtnPaint();
    if(sndOn)setSnd(soundState());
    toast2(sndOn?'报警提示音：开':'报警提示音：静音');
  }

  // ================= 刀具窗口 =================
  function toolSvg(type){
    var h='<svg viewBox="0 0 140 200" xmlns="http://www.w3.org/2000/svg">'+
      '<defs><linearGradient id="tg1" x1="0" y1="0" x2="1" y2="0">'+
      '<stop offset="0" stop-color="#fbfcfd"/><stop offset=".45" stop-color="#c9d4da"/>'+
      '<stop offset="1" stop-color="#7f8d95"/></linearGradient></defs>'+
      '<polygon points="42,8 98,8 90,30 50,30" fill="url(#tg1)" stroke="#6f7d85"/>'+
      '<polygon points="50,30 90,30 80,70 60,70" fill="url(#tg1)" stroke="#6f7d85"/>'+
      '<rect x="63" y="70" width="14" height="18" fill="#5c6a72"/>';
    if(type==='ball')h+='<rect x="66" y="88" width="8" height="50" fill="#aebbc2"/><circle cx="70" cy="146" r="10" fill="#b8c4ca"/>';
    else if(type==='drill')h+='<rect x="67" y="88" width="6" height="44" fill="#aebbc2"/><polygon points="62,132 78,132 70,172" fill="#b8c4ca"/>';
    else if(type==='chamfer')h+='<rect x="66" y="88" width="8" height="42" fill="#aebbc2"/><polygon points="55,130 85,130 70,152" fill="#b8c4ca"/>';
    else if(type==='face')h+='<rect x="40" y="88" width="60" height="22" fill="#9fadb5"/><rect x="34" y="110" width="72" height="8" fill="#7f8d95"/>';
    else h+='<rect x="65" y="88" width="10" height="54" fill="#aebbc2"/><polygon points="60,142 80,142 73,164 67,164" fill="#b8c4ca"/>';
    return h+'</svg>';
  }
  function buildToolList(){
    var box=$('cncToolList');if(!box)return;
    var html='<div class="th"><span>号码</span><span>名称</span><span>直径</span></div>';
    TOOLS.forEach(function(t){
      html+='<div class="tr'+(t.n===toolSel?' sel':'')+(t.n===S.tool?' cur':'')+'" data-t="'+t.n+'">'+
        '<span>'+t.n+'</span><span>'+t.name+'</span><span>Φ'+t.dia+'</span></div>';
    });
    box.innerHTML=html;
  }
  function renderToolPrev(n){
    var t=toolByNo(n||S.tool);
    var nm=$('cncToolNm'),pic=$('cncToolPic'),kv=$('cncToolKv');
    if(nm)nm.textContent=t.n+' '+t.name+' Φ'+t.dia;
    if(pic)pic.innerHTML=toolSvg(t.type);
    if(kv)kv.innerHTML='<span>主轴转速</span><b>'+t.sp+' rpm</b>'+
      '<span>进给速度</span><b>'+t.feed+' mm/min</b>'+
      '<span>刀补号</span><b>H'+Number(t.n.slice(1))+' / D'+Number(t.n.slice(1))+'</b>'+
      '<span>类型</span><b>'+({flat:'平底立铣刀',ball:'球头铣刀',drill:'钻头',chamfer:'倒角刀',face:'面铣刀'}[t.type]||'立铣刀')+'</b>';
  }
  function openToolDlg(){
    toolSel=S.tool;buildToolList();renderToolPrev(toolSel);
    var d=$('cncToolDlg');if(d)d.classList.add('on');
  }
  function closeToolDlg(){var d=$('cncToolDlg');if(d)d.classList.remove('on');}
  function loadTool(n){
    var t=toolByNo(n);if(!t)return;
    emitTrainingEvidence('tool_setting','load_tool',true,'已选择并装入刀具 '+t.n+' '+t.name+'；仿真操作证据');
    S.tool=t.n;S.toolKind=t.type;
    if(window.toolSetToolKind)window.toolSetToolKind(t.type);
    render();renderPane();buildToolList();renderToolPrev(t.n);
    toast2('已装入主轴：'+t.n+' '+t.name+' Φ'+t.dia);
  }

  // ================= 点击机床操作面板后的快捷卡 =================
  function openQuick(){var q=$('cncQuick');if(q)q.classList.add('on');}
  function closeQuick(){var q=$('cncQuick');if(q)q.classList.remove('on');}

  function initExtras(){
    var clampBtn=$('cncClampBtn');
    if(clampBtn&&!clampBtn.getAttribute('data-bind')){
      clampBtn.setAttribute('data-bind','1');
      clampBtn.addEventListener('click',function(){
        S.clamped=!S.clamped;
        clampBtn.textContent=S.clamped?'松开工件':'夹紧工件';
        clampBtn.classList.toggle('active',S.clamped);
        if(S.clamped)emitTrainingEvidence('clamping','workpiece_clamp',true,'学生在仿真操作台执行工件夹紧动作；尚未连接实体夹具传感器');
        render();toast2(S.clamped?'工件已夹紧（仿真状态）':'工件已松开（仿真状态）');
      });
    }
    var sb=$('cncSndBtn');
    if(sb&&!sb.getAttribute('data-bind')){
      sb.setAttribute('data-bind','1');
      sb.addEventListener('click',function(){toggleSnd();});
      sndBtnPaint();
    }
    var lst=$('cncToolList');
    if(lst&&!lst.getAttribute('data-bind')){
      lst.setAttribute('data-bind','1');
      lst.addEventListener('click',function(e){
        var r=e.target.closest('.tr');if(!r)return;
        toolSel=r.getAttribute('data-t');
        buildToolList();renderToolPrev(toolSel);
      });
    }
    ['cncToolDlgX','cncToolExit'].forEach(function(id){
      var b=$(id);if(b&&!b.getAttribute('data-bind')){b.setAttribute('data-bind','1');b.addEventListener('click',closeToolDlg);}
    });
    var ld=$('cncToolLoad');
    if(ld&&!ld.getAttribute('data-bind')){ld.setAttribute('data-bind','1');ld.addEventListener('click',function(){loadTool(toolSel);closeToolDlg();});}
    var ed=$('cncToolEdit');
    if(ed&&!ed.getAttribute('data-bind')){ed.setAttribute('data-bind','1');ed.addEventListener('click',function(){toast2('刀具参数：'+toolSel+' 按标准参数预设，可直接装入主轴');});}
    var clr=$('cncToolClr');
    if(clr&&!clr.getAttribute('data-bind')){clr.setAttribute('data-bind','1');clr.addEventListener('click',function(){
      S.spindle=false;S.rpm=0;S.tool='';push();render();
      var nm=$('cncToolNm');if(nm)nm.textContent='主轴未装刀';
      toast2('已清除主轴刀具（主轴停止）');
    });}
    var qc=$('cncQuick');
    if(qc&&!qc.getAttribute('data-bind')){
      qc.setAttribute('data-bind','1');
      $('cncQuickClose').addEventListener('click',closeQuick);
      qc.addEventListener('click',function(e){
        var b=e.target.closest('button[data-q]');if(!b)return;
        var a=b.getAttribute('data-q');
        if(a==='cycleStart')cycleStart();
        else if(a==='hold')feedHold();
        else if(a==='stop')cycleStop();
        else if(a==='emg'){
          S.emg=true;S.running=false;S.paused=false;motion=null;S.spindle=false;S.rpm=0;
          push();render();renderPane();toast2('急停已按下：按「复位」解除');
        }
        else if(a==='door')toggleDoor();
        else if(a==='tool')openToolDlg();
        else if(a==='warn'){
          S.warn='刀具快速接近工件但主轴未启动（碰撞预警）';
          push();render();toast2('碰撞预警：请先启动主轴 M03');
        }
        else if(a==='alarm'){
          alarmSet('X 轴到达软限位（-80.000 mm），轴已停止');
          toast2('报警：按「复位」解除');
        }
        else if(a==='spindle'){
          S.spindle=!S.spindle;
          S.rpm=S.spindle?Math.round((S.rpm||3000)*S.spOvr/100):0;
          push();render();toast2(S.spindle?'主轴正转 M03':'主轴停止 M05');
        }
      });
    }
  }

  function push(){
    if(window.updateToolSetter3D){
      window.updateToolSetter3D(S.pos.x,S.pos.y,S.pos.z,S.spindle?'milling':'approach',S.spindle?S.rpm:0);
    }
  }

  function render(){
    if(!$('cncX'))return;
    var src=S.coordMode==='cmd'?S.cmd:S.pos;
    $('cncX').textContent=f(src.x);
    $('cncX').className='';
    $('cncY').textContent=f(src.y);
    $('cncY').className='';
    $('cncZ').textContent=f(src.z);
    $('cncZ').className='';
    $('cncA').textContent=(src.a||0).toFixed(3);
    $('cncUnit').textContent=S.unit==='inch'?'inch':'mm';
    var cmdEl=$('cncCmdCoord');if(cmdEl)cmdEl.textContent='指令 X'+f(S.cmd.x)+'  Y'+f(S.cmd.y)+'  Z'+f(S.cmd.z);
    // 右侧小号坐标列（X/Y/Z/A 指令值）
    ['MX','MY','MZ','MA'].forEach(function(sfx){
      var el=$('cnc'+sfx);if(!el)return;
      var v=sfx==='MX'?S.cmd.x:sfx==='MY'?S.cmd.y:sfx==='MZ'?S.cmd.z:(S.cmd.a||0);
      el.textContent=f(v);
      var row=el.parentElement;if(row)row.classList.toggle('neg',v<0);
    });
    var gEl=$('cncG');if(gEl)gEl.textContent=S.door?'40':'40';
    var tEl=$('cncT');if(tEl)tEl.textContent=('000'+Number(toolNoOf(S.tool).slice(1))).slice(-3);
    var fEl=$('cncF');if(fEl)fEl.textContent=S.running?f(300*S.feedOvr/100):'0.000';
    var sEl=$('cncS');if(sEl)sEl.textContent=String(S.spindle?S.rpm:0);
    var fo2=$('cncFovr2');if(fo2)fo2.textContent=S.feedOvr+'%';
    var so2=$('cncSovr2');if(so2)so2.textContent=S.spOvr+'%';
    var chip=$('cncModeChip');if(chip)chip.textContent=modeChip();
    $('cncStageState').textContent='工件：'+(S.clamped?'已夹紧':'未夹紧')+'　防护门：'+(S.door?'打开':'关闭')+'　主轴：'+(S.spindle?('正转 '+S.rpm+' rpm'):'停止')+'　冷却：'+(S.coolant?'开':'关')+'　刀具：'+(S.tool||'未装刀');
    var bar=$('cncAlarmBar');
    var bad=!!(S.emg||S.alarm);
    bar.textContent=S.emg?'急停 EMG 已按下':(S.alarm?'报警：'+S.alarm:'状态：'+(S.running?(S.paused?'进给保持':'循环运行中'):'待机'));
    bar.style.color=bad?'#ffffff':'#245064';
    bar.classList.toggle('bad',bad);
    // 报警同时显示在机床外面的横幅上（不在面板里）
    var strip=$('cncAlarmStrip'),stripText=$('cncAlarmStripText');
    if(strip){
      strip.classList.toggle('on',bad||!!(S.door||S.paused));
      strip.classList.toggle('warn',!bad&&(S.door||S.paused));
      if(stripText){
        stripText.textContent=S.emg?'急停已按下：所有轴停止，按“复位”解除':
          (S.alarm?('报警：'+S.alarm):(S.door?'提示：防护门未关闭，循环启动被门锁禁止':''));
      }
    }
    // 机床顶部三色报警灯
    if(window.toolSetAlarm){
      window.toolSetAlarm(S.emg||S.alarm?'red':((S.door||S.paused||S.warn)?'amber':'green'));
    }
    // 报警灯同步：只在报警时闪，预警常亮琥珀，正常熄灭；并有声音提示
    setSnd(soundState());
    var alarmRow=$('stAlarm');
    if(alarmRow){var rw=alarmRow.closest?alarmRow.closest('.row'):null;if(rw)rw.classList.toggle('bad',bad);}
    $('cncProgState').textContent=(S.emg||S.alarm?'ALM':(S.running?(S.paused?'PAUSE':'RUN'):'RDY'))+'  '+(S.line+1)+'/'+PROG.length;
    $('cncBuf').textContent=S.buf+(S.insert?'▊':'█');
    $('cncDoorBtn').textContent=S.door?'关防护门':'开防护门';
    $('cncGuardBtn').textContent=S.guard?'隐藏外罩':'显示外罩';
    $('cncFeedOvrV').textContent=S.feedOvr+'%';
    $('cncSpOvrV').textContent=S.spOvr+'%';
    var side={stMode:modeText().split(' ')[0],stCycle:S.running?(S.paused?'进给保持':'运行中'):'待机',
      stLine:(PROG[S.line]||PROG[0]).n,stSp:(S.spindle?S.rpm:0)+' rpm',
      stFeed:Math.round(300*S.feedOvr/100)+' mm/min',stTool:S.tool,
      stDoor:S.door?'打开':'关闭',stAlarm:S.emg?'急停':(S.alarm||'无')};
    Object.keys(side).forEach(function(id){var el=$(id);if(el)el.textContent=side[id];});
    document.querySelectorAll('#cncModes .cnc-mode').forEach(function(b){
      b.classList.toggle('active',b.getAttribute('data-mode')===S.mode);
    });
    document.querySelectorAll('#cncJogRow .cnc-jogbtn[data-step]').forEach(function(b){
      b.classList.toggle('on',Number(b.getAttribute('data-step'))===S.step);
    });
  }

  function renderProg(){
    var box=$('cncProgLines');if(!box)return;
    var html='';
    for(var i=0;i<PROG.length;i++){
      var cur=(S.running||S.paused)&&i===S.line?' cur':'';
      html+='<div class="cnc-line'+cur+'" data-i="'+i+'"><span>'+PROG[i].n+'</span>'+PROG[i].t+'</div>';
    }
    box.innerHTML=html;
    var el=box.querySelector('.cnc-line.cur');
    if(el){box.scrollTop=Math.max(0,el.offsetTop-box.clientHeight/2);}
  }

  function paneRow(k,v){return '<div class="cnc-info-row"><span>'+k+'</span><b>'+v+'</b></div>';}
  function renderPane(){
    var pv=$('cncProgView'),iv=$('cncInfoView');
    if(!pv||!iv)return;
    pv.style.display=S.tab==='program'?'flex':'none';
    iv.style.display=S.tab==='program'?'none':'flex';
    if(S.tab==='program'){renderProg();return;}
    var html='';
    if(S.tab==='diag'){
      html='<div class="cnc-info-title">系统诊断 / 报警</div>'+
        paneRow('报警状态',S.emg?'急停':(S.alarm||'无报警'))+
        paneRow('伺服 X',S.running?'负载 42%':'待机')+
        paneRow('伺服 Y',S.running?'负载 37%':'待机')+
        paneRow('伺服 Z',S.running?'负载 56%':'待机')+
        paneRow('主轴',S.spindle?('运行 '+S.rpm+' rpm'):'停止')+
        paneRow('安全门',S.door?'打开·门锁断开':'关闭·门锁正常')+
        paneRow('冷却液',S.coolant?'开':'关')+
        paneRow('当前刀具',S.tool)+
        paneRow('循环方式',S.mode==='single'?'单段':'连续');
    }else if(S.tab==='set'){
      html='<div class="cnc-info-title">设置 / 工件坐标系</div>'+
        paneRow('G54 X',f(0))+paneRow('G54 Y',f(0))+paneRow('G54 Z',f(0))+
        paneRow('刀补 T01',f(0))+
        paneRow('进给倍率',S.feedOvr+'%')+
        paneRow('主轴倍率',S.spOvr+'%')+
        paneRow('快速移动',S.rapid?'开':'关')+
        paneRow('单位',S.unit==='inch'?'英寸':'毫米')+
        paneRow('插入/改写',S.insert?'插入':'改写');
    }else{
      html='<div class="cnc-info-title">维护 / 状态监视</div>'+
        paneRow('主轴累计运行','12 h 36 min')+
        paneRow('润滑状态','正常')+
        paneRow('导轨油压','4.2 MPa')+
        paneRow('气源压力','0.62 MPa')+
        paneRow('冷却液位','78%')+
        paneRow('下次保养','剩余 48 h')+
        paneRow('系统版本','HNC-8 SIM 3.2');
    }
    iv.innerHTML=html;
  }

  function setMode(m){
    if(S.running&&m!=='auto'&&m!=='single'){
      S.running=false;S.paused=false;motion=null;S.line=0;
    }
    S.mode=m;
    if(m!=='mdi')S.buf='';
    render();renderPane();
  }

  function alarmSet(msg){
    S.alarm=msg;toast2(msg);render();renderPane();
  }

  function jog(axis,dir){
    if(S.running&&!S.paused){toast2('自动运行中不可点动，请先按停止');return;}
    var steps=[0.001,0.01,0.1];
    var d=steps[S.step]*dir*(S.rapid?10:1);
    var v=S.pos[axis]+d;
    var lim=LIM[axis];
    if(lim&&(v<lim[0]||v>lim[1])){
      S.warn='';
      alarmSet(axis.toUpperCase()+' 轴到达软限位 '+lim[dir>0?1:0]+' mm，继续移动被禁止');
      return;
    }
    if(!lim)v=Math.max(-360,Math.min(360,v));
    S.pos[axis]=Number(v.toFixed(3));
    S.cmd[axis]=S.pos[axis];
    if(S.alarm&&S.alarm.indexOf('软限位')>=0)S.alarm='';
    S.warn='';
    push();render();
  }

  function execBlock(text,cb){
    cb=cb||function(){};
    var t=String(text).replace(/\(.*?\)/g,' ').toUpperCase();
    var words=[],re=/([A-Z])\s*(-?\d*\.?\d+)/g,m2;
    while((m2=re.exec(t))){words.push([m2[1],parseFloat(m2[2])]);}
    var gs=[],ms=[],tg={},F=null,Sv=null,Tn=null,Iv=null,Jv=null;
    words.forEach(function(w){
      var k=w[0],v=w[1];
      if(k==='X'&&!isNaN(v))tg.x=v;
      else if(k==='Y'&&!isNaN(v))tg.y=v;
      else if(k==='Z'&&!isNaN(v))tg.z=v;
      else if(k==='I'&&!isNaN(v))Iv=v;
      else if(k==='J'&&!isNaN(v))Jv=v;
      else if(k==='G'&&!isNaN(v))gs.push(v);
      else if(k==='M'&&!isNaN(v))ms.push(v);
      else if(k==='F'&&!isNaN(v))F=v;
      else if(k==='S'&&!isNaN(v))Sv=v;
      else if(k==='T'&&!isNaN(v))Tn=v;
    });
    if(Sv!==null){S.rpm=Math.round(Sv*S.spOvr/100);}
    if(Tn!==null){S.tool=toolNoOf('T'+Tn);}
    ms.forEach(function(m){
      if(m===3){S.spindle=true;if(!S.rpm)S.rpm=3000;}
      else if(m===4){S.spindle=true;if(!S.rpm)S.rpm=3000;}
      else if(m===5){S.spindle=false;S.rpm=0;}
      else if(m===6){var t6=toolByNo(S.tool);S.toolKind=t6.type;if(window.toolSetToolKind)window.toolSetToolKind(t6.type);window.__pkGen=(Number(window.__pkGen)||0)+1;toast2('刀库换刀完成：'+S.tool+' '+t6.name+' 已装入主轴');}
      else if(m===8){S.coolant=true;if(window.toolSetCoolant)window.toolSetCoolant(true);}
      else if(m===9){S.coolant=false;if(window.toolSetCoolant)window.toolSetCoolant(false);}
    });
    // 软限位 / 碰撞预判：真机同样会先报警再停机
    var over=null;
    if(tg.x!==undefined&&(tg.x<LIM.x[0]||tg.x>LIM.x[1]))over='X 轴程序超程 '+tg.x+' mm（允许 '+LIM.x[0]+'~'+LIM.x[1]+'）';
    else if(tg.y!==undefined&&(tg.y<LIM.y[0]||tg.y>LIM.y[1]))over='Y 轴程序超程 '+tg.y+' mm（允许 '+LIM.y[0]+'~'+LIM.y[1]+'）';
    else if(tg.z!==undefined&&(tg.z<LIM.z[0]||tg.z>LIM.z[1]))over='Z 轴程序超程 '+tg.z+' mm（允许 '+LIM.z[0]+'~'+LIM.z[1]+'）';
    if(over){S.running=false;S.paused=false;motion=null;alarmSet(over+'，循环已停止');return;}
    if(tg.z!==undefined&&Number(tg.z)<1.5&&!S.spindle){S.warn='刀具快速接近工件但主轴未启动（碰撞预警）';}
    else if(S.warn&&S.warn.indexOf('碰撞预警')>=0){S.warn='';}
    var hasMove=(tg.x!==undefined||tg.y!==undefined||tg.z!==undefined);
    if(tg.x!==undefined)S.cmd.x=tg.x;
    if(tg.y!==undefined)S.cmd.y=tg.y;
    if(tg.z!==undefined)S.cmd.z=tg.z;
    push();render();
    if(!hasMove){setTimeout(cb,170);return;}
    var rapid=gs.indexOf(0)>=0;
    var speed=rapid?(70*S.feedOvr/100):Math.max(2,((F||300)/60)*(S.feedOvr/100)*2.0);
    // G02 顺圆 / G03 逆圆：按圆心 I J 做圆弧插补
    var isArc=(gs.indexOf(2)>=0||gs.indexOf(3)>=0);
    if(isArc&&Iv!==null){
      var cw=gs.indexOf(2)>=0;
      var cx0=S.pos.x+(Iv||0),cy0=S.pos.y+(Jv||0);
      var rr=Math.hypot(S.pos.x-cx0,S.pos.y-cy0);
      if(rr>0.02){
        var a0=Math.atan2(S.pos.y-cy0,S.pos.x-cx0);
        var tx=(tg.x!==undefined?tg.x:S.pos.x),ty=(tg.y!==undefined?tg.y:S.pos.y);
        var full=(Math.abs(tx-S.pos.x)<1e-4&&Math.abs(ty-S.pos.y)<1e-4);
        var a1=Math.atan2(ty-cy0,tx-cx0),da;
        if(full){da=cw?-2*Math.PI:2*Math.PI;}
        else{da=a1-a0;if(cw){while(da>=-1e-6)da-=2*Math.PI;}else{while(da<=1e-6)da+=2*Math.PI;}}
        var z0=S.pos.z,z1=(tg.z!==undefined?tg.z:S.pos.z);
        var len=Math.abs(da)*rr+Math.abs(z1-z0);
        window.__cncSpinDir=(Number(da)<0)?1:-1;
        if(z1<-0.05&&window.toolCarve){window.toolCarve(0.004,a0,da,rr,Math.abs(z1));}
        motion={type:'arc',cx:cx0,cy:cy0,r:rr,a0:a0,da:da,z0:z0,z1:z1,len:Math.max(.01,len),s:0,speed:speed,last:performance.now(),cb:cb};
        return;
      }
    }
    motion={to:tg,speed:speed,last:performance.now(),cb:cb};
  }

  function runStep(){
    if(!S.running||S.paused)return;
    if(S.line>=PROG.length){
      S.running=false;S.paused=false;S.line=0;
      render();renderPane();
      emitTrainingEvidence('machining_check','cycle_complete',!S.emg&&!S.alarm,'程序执行至 M30 并正常结束；仿真加工完成检查');
      toast2('程序结束 M30，已回到程序头');
      return;
    }
    renderProg();render();
    var blk=PROG[S.line];
    execBlock(blk.t,function(){
      if(!S.running)return;
      S.line++;
      if(S.mode==='single'){
        S.paused=true;renderProg();render();
        toast2('单段执行完成：'+blk.n+'，按循环启动继续');
        return;
      }
      runStep();
    });
  }

  function cycleStart(){
    if(S.emg){toast2('急停未复位：请按“复位”键');return;}
    if(S.mode==='ref'){doRef();return;}
    if(S.mode==='mdi'){execBuf();return;}
    if(S.mode==='jog'||S.mode==='handle'){
      setMode('auto');toast2('已切到自动方式并启动循环');
    }
    if(S.door){alarmSet('安全门未关闭（门锁保护），无法启动循环');return;}
    if(!S.clamped){toast2('工件尚未夹紧，请先执行“夹紧工件”');return;}
    if(!S.running){
      emitTrainingEvidence('safety_check','cycle_precheck',!S.door&&!S.emg&&!S.alarm,'循环启动前检查：急停未按下、防护门关闭且无报警；仿真联锁状态');
      emitTrainingEvidence('program_setup','program_precheck',PROG.length>0&&PROG.some(function(x){return /M30/i.test(x.t);})&&PROG.some(function(x){return /G54/i.test(x.t);}),'已检查当前程序包含工件坐标系及程序结束指令；仿真程序校验');
      S.running=true;S.paused=false;S.alarm='';
      if(window.toolFocusCut)window.toolFocusCut();
      if(S.line>=PROG.length)S.line=0;
      renderPane();runStep();
    }else if(S.paused){
      S.paused=false;
      if(motion)motion.last=performance.now();
      render();
      toast2('继续执行');
      if(!motion)runStep();
    }
  }

  function feedHold(){
    if(!S.running){toast2('循环未运行');return;}
    S.paused=!S.paused;
    if(!S.paused&&motion)motion.last=performance.now();
    render();renderPane();
    toast2(S.paused?'进给保持':'恢复进给');
  }

  function cycleStop(){
    S.running=false;S.paused=false;motion=null;S.line=0;
    render();renderProg();renderPane();
    toast2('循环停止，程序已复位到 N10');
  }

  function resetAll(){
    S.emg=false;S.alarm='';S.running=false;S.paused=false;motion=null;S.line=0;S.buf='';
    S.spindle=false;S.rpm=0;S.coolant=false;S.tool='T01';S.warn='';
    if(window.toolSetCoolant)window.toolSetCoolant(false);
    if(window.toolResetCut)window.toolResetCut();
    if(window.toolClearPocket)window.toolClearPocket();
    render();renderProg();renderPane();
    toast2('系统复位完成');
  }

  function doRef(){
    if(S.running){toast2('循环运行中');return;}
    S.alarm='';S.running=false;S.paused=false;
    toast2('开始回参考点：Z → X → Y');
    motion={to:{z:30},speed:150,last:performance.now(),cb:function(){
      motion={to:{x:0},speed:150,last:performance.now(),cb:function(){
        motion={to:{y:0},speed:150,last:performance.now(),cb:function(){
          render();toast2('X/Y/Z 已回到参考点');
        }};
      }};
    }};
  }

  function execBuf(){
    var b=S.buf.trim();
    if(!b){toast2('录入区为空：请用键盘输入指令，如 G01 X10 F200');return;}
    if(S.running&&!S.paused){toast2('循环运行中，无法执行录入指令');return;}
    var blocks=b.split(/[;\n]+/).filter(Boolean);
    S.buf='';render();
    var i=0;
    (function next(){
      if(i>=blocks.length){render();return;}
      var blk=blocks[i++];
      execBlock(blk,function(){setTimeout(next,50);});
    })();
    toast2('MDI 执行：'+b);
  }

  function toggleDoor(){
    var wasOpen=S.door;S.door=!S.door;
    if(wasOpen&&!S.door&&!S.emg&&!S.alarm)emitTrainingEvidence('safety_check','door_interlock_test',true,'已完成防护门开闭及门锁复位检查；仿真联锁证据');
    if(window.toolSetDoor)window.toolSetDoor(S.door);
    if(S.door&&S.running&&!S.paused){
      S.paused=true;
      alarmSet('安全门打开：进给保持，关门后按循环启动继续');
    }else if(!S.door&&S.alarm&&S.alarm.indexOf('安全门')>=0){
      S.alarm='';
    }
    render();renderPane();
    toast2(S.door?'防护门已打开（门锁断开）':'防护门已关闭（门锁闭合）');
  }

  function toggleGuard(){
    if(typeof window.toggleToolMachineGuard==='function'){
      window.toggleToolMachineGuard();
      S.guard=window.toolMachineGuardVisible!==false;
      render();
    }
  }

  // 键盘排布照 HNC-8 真机面板
  var PAD=[
    ['X','Y','Z','⌫','取消','复位',''],
    ['M','S','T','1','2','3',''],
    ['U','J','K','W','4','5','6'],
    ['E','G','F','P','7','8','9'],
    ['N','%','空格','0','.','-','']
  ];

  function buildPad(){
    var pad=$('cncPad');if(!pad||pad.getAttribute('data-built'))return;
    PAD.forEach(function(row){
      var r=document.createElement('div');r.className='cnc-padrow';
      row.forEach(function(k){
        var b=document.createElement('button');
        if(!k){b.className='cnc-key blank';b.disabled=true;b.textContent='';r.appendChild(b);return;}
        b.className='cnc-key'+(k==='复位'?' yel':'');
        b.setAttribute('data-k',k);
        b.innerHTML=(k==='⌫'?'退格':k);
        r.appendChild(b);
      });
      pad.appendChild(r);
    });
    pad.addEventListener('click',function(e){
      var b=e.target.closest('.cnc-key');if(!b||b.disabled)return;
      hitKey(b.getAttribute('data-k'));
      b.classList.add('on');setTimeout(function(){b.classList.remove('on');},120);
    });
    pad.setAttribute('data-built','1');
  }

  // 右侧十字键区：翻页 / 点动方向 / 步距 / 删除 / 确认
  function buildArrowPad(){
    var box=$('cncArrowPad');if(!box||box.getAttribute('data-built'))return;
    var g=document.createElement('div');g.className='cnc-arrowgrid';
    [['上页','pageUp'],['上档','shift'],['▲','jog+'],['▼','jog-'],['◀','ax-'],['▶','ax+'],
     ['×1','st0'],['×10','st1'],['×100','st2'],['下页','pageDn'],['删除','del'],['确认','enter']].forEach(function(it){
      var b=document.createElement('button');
      b.className='cnc-key';b.textContent=it[0];b.setAttribute('data-na',it[1]);
      g.appendChild(b);
    });
    box.appendChild(g);
    box.addEventListener('click',function(e){
      var b=e.target.closest('.cnc-key');if(!b)return;
      var a=b.getAttribute('data-na');if(!a)return;
      if(a==='pageUp'){var l=$('cncProgLines');if(l)l.scrollTop-=l.clientHeight*0.8;}
      else if(a==='pageDn'){var l2=$('cncProgLines');if(l2)l2.scrollTop+=l2.clientHeight*0.8;}
      else if(a==='shift'){toast2('上档键：组合输入暂未启用');}
      else if(a==='jog+'){jog(S.axis,1);}
      else if(a==='jog-'){jog(S.axis,-1);}
      else if(a==='ax-'){var ks=['x','y','z','a'];S.axis=ks[(ks.indexOf(S.axis)+3)%4];render();toast2('已选择 '+S.axis.toUpperCase()+' 轴');}
      else if(a==='ax+'){var ks2=['x','y','z','a'];S.axis=ks2[(ks2.indexOf(S.axis)+1)%4];render();toast2('已选择 '+S.axis.toUpperCase()+' 轴');}
      else if(a==='st0'){S.step=0;render();}
      else if(a==='st1'){S.step=1;render();}
      else if(a==='st2'){S.step=2;render();}
      else if(a==='del'){hitKey('取消');}
      else if(a==='enter'){hitKey('⏎');}
      b.classList.add('on');setTimeout(function(){b.classList.remove('on');},120);
    });
    box.setAttribute('data-built','1');
  }

  // 蓝色功能键（真机面板右下）：循环启动 / 程序启动 / MDI 录入 / 刀补 / 诊断 / 位置
  function buildBlueKeys(){
    var box=$('cncBlueKeys');if(!box||box.getAttribute('data-built'))return;
    [['循环启动','cycleStart'],['程序启动','programStart'],['MDI 录入','mdi'],
     ['刀补','toolComp'],['诊断','diag'],['位置','pos']].forEach(function(it){
      var b=document.createElement('button');
      b.className='cnc-bkey';b.textContent=it[0];b.setAttribute('data-bk',it[1]);
      box.appendChild(b);
    });
    box.addEventListener('click',function(e){
      var b=e.target.closest('.cnc-bkey');if(!b)return;
      var a=b.getAttribute('data-bk');
      if(a==='cycleStart'){cycleStart();}
      else if(a==='programStart'){S.line=0;S.paused=false;setMode('auto');cycleStart();}
      else if(a==='mdi'){setMode('mdi');}
      else if(a==='toolComp'){toast2('刀补：当前刀具 '+S.tool+' 补偿值 H'+(S.tool==='T01'?1:2)+' D'+(S.tool==='T01'?1:2));}
      else if(a==='diag'){S.tab='diag';document.querySelectorAll('#cncSim .cnc-tab').forEach(function(t){t.classList.toggle('active',t.getAttribute('data-tab')==='diag');});renderPane();}
      else if(a==='pos'){S.tab='program';document.querySelectorAll('#cncSim .cnc-tab').forEach(function(t){t.classList.toggle('active',t.getAttribute('data-tab')==='program');});renderPane();}
      b.classList.add('on');setTimeout(function(){b.classList.remove('on');},120);
    });
    box.setAttribute('data-built','1');
  }

  // 机床操作按钮条（在机床外侧，像真机面板上的实体按钮）
  function buildFuncGrid(){
    var g=$('cncBtnStrip');if(!g||g.getAttribute('data-built'))return;
    var items=[
      ['循环启动','start','cycleStart'],['进给保持','hold','feedHold'],['停止','stop','cycleStop'],
      ['急停','emg','emg'],['主轴正转','','spindleFwd'],['主轴反转','','spindleRev'],
      ['冷却开/关','','coolantToggle'],['刀库转位','','toolChange']
    ];
    items.forEach(function(it){
      var b=document.createElement('button');
      b.className='cnc-mbtn'+(it[1]?' '+it[1]:'');
      b.textContent=it[0];b.setAttribute('data-act',it[2]);
      g.appendChild(b);
    });
    g.addEventListener('click',function(e){
      var b=e.target.closest('.cnc-mbtn');if(!b)return;
      var act=b.getAttribute('data-act');
      if(act==='cycleStart')cycleStart();
      else if(act==='feedHold')feedHold();
      else if(act==='cycleStop')cycleStop();
      else if(act==='spindleFwd'){S.spindle=true;if(!S.rpm)S.rpm=Math.round(3000*S.spOvr/100);push();render();toast2('主轴正转 M03');}
      else if(act==='spindleStop'){S.spindle=false;S.rpm=0;push();render();toast2('主轴停止 M05');}
      else if(act==='spindleRev'){S.spindle=true;if(!S.rpm)S.rpm=Math.round(3000*S.spOvr/100);push();render();toast2('主轴反转 M04');}
      else if(act==='coolantToggle'){
        S.coolant=!S.coolant;
        if(window.toolSetCoolant)window.toolSetCoolant(S.coolant);
        render();toast2(S.coolant?'冷却液开 M08':'冷却液关 M09');
      }
      else if(act==='toolChange'){openToolDlg();}
      else if(act==='emg'){
        S.emg=true;S.running=false;S.paused=false;motion=null;
        S.spindle=false;S.rpm=0;push();render();renderPane();
        toast2('急停已按下：所有轴停止，需按复位解除');
      }
    });
    g.setAttribute('data-built','1');
  }

  // 屏幕底部软功能键（照原图：选择程序 / 编辑程序 / 校验 …）
  function buildHncFkeys(){
    var g=$('cncFuncGrid');if(!g||g.getAttribute('data-built'))return;
    var items=[
      ['选择\n程序','selProg'],['编辑\n程序','editProg'],['校验','verify'],['任意行\n执行','runLine'],
      ['相对\n清零','zeroRel'],['显示\n方式','coordToggle'],['轨迹\n显示','fitView'],['二维\n清','clr2D']
    ];
    items.forEach(function(it){
      var b=document.createElement('button');
      b.className='cnc-fbtn';
      b.innerHTML=it[0].replace('\n','<br>');
      b.setAttribute('data-fk',it[1]);
      g.appendChild(b);
    });
    g.addEventListener('click',function(e){
      var b=e.target.closest('.cnc-fbtn');if(!b)return;
      var a=b.getAttribute('data-fk');
      if(a==='selProg'){S.tab='program';renderPane();toast2('已选择程序 '+PROG[0].n);}
      else if(a==='editProg'){setMode('mdi');toast2('进入 MDI 录入，可输入指令');}
      else if(a==='verify'){S.paused=!S.paused;render();toast2(S.paused?'校验：单段暂停':'校验：连续运行');}
      else if(a==='runLine'){execBlock(S.line);toast2('执行当前段 '+PROG[S.line].n);}
      else if(a==='zeroRel'){S.pos.x=0;S.pos.y=0;S.pos.z=0;S.pos.a=0;push();render();toast2('相对坐标已清零');}
      else if(a==='coordToggle'){S.coordMode=S.coordMode==='cmd'?'actual':'cmd';document.querySelectorAll('#cncSim .cnc-ctab').forEach(function(x){x.classList.toggle('active',x.getAttribute('data-coord')===S.coordMode);});render();toast2(S.coordMode==='cmd'?'显示机床指令坐标':'显示机床实际坐标');}
      else if(a==='fitView'){if(window.toolFitView)window.toolFitView();toast2('轨迹显示：视角已复位');}
      else if(a==='clr2D'){toast2('二维图形清除：当前无残留轨迹');}
    });
    g.setAttribute('data-built','1');
  }

  function buildBlankRow(){
    var box=$('cncBlankRow');if(!box||box.getAttribute('data-built'))return;
    for(var i=0;i<8;i++){var b=document.createElement('b');box.appendChild(b);}
    box.setAttribute('data-built','1');
  }
  function hitKey(k){
    if(!k)return;
    if(k==='X'||k==='Y'||k==='Z'||k==='A'){
      if(S.mode==='mdi'){appendKey(k);}
      else{S.axis=k.toLowerCase();render();toast2('已选择 '+k+' 轴，用方向键或点动键移动');}
      return;
    }
    switch(k){
      case '◀': jog(S.axis,-1);return;
      case '▶': jog(S.axis,1);return;
      case '▲': jog(S.axis,1);return;
      case '▼': jog(S.axis,-1);return;
      case '空格': if(S.buf.length<56){if(S.mode!=='mdi')setMode('mdi');S.buf+=' ';render();}return;
      case '⌫': S.buf=S.buf.slice(0,-1);render();return;
      case '⏎': execBuf();return;
      case '翻页':
        var box=$('cncProgLines');
        if(box)box.scrollTop=box.scrollTop+box.clientHeight*0.6;
        return;
      case '取消':
        S.buf='';S.alarm='';render();renderPane();toast2('已取消输入 / 清除报警');return;
      case '插入':
        S.insert=!S.insert;render();toast2(S.insert?'插入方式':'改写方式');return;
      case '单位':
        S.unit=S.unit==='mm'?'inch':'mm';render();renderPane();toast2('显示单位：'+(S.unit==='inch'?'英寸':'毫米'));return;
      case '快进':
        S.rapid=!S.rapid;render();toast2(S.rapid?'快速移动 ×10':'快速移动关闭');return;
      case '手轮': setMode('handle');toast2('手轮模式：方向键按倍率微动');return;
      case '复位': resetAll();return;
      default: appendKey(k);
    }
  }

  function appendKey(k){

    if(S.buf.length>56)return;
    if(S.mode!=='mdi')setMode('mdi');
    S.buf+=k;render();
  }

  function tick(ts){
    rafId=requestAnimationFrame(tick);
    if(motion&&!S.paused){
      var dt=Math.min(0.12,(ts-(motion.last||ts))/1000);
      motion.last=ts;
      if(motion.type==='arc'){
        motion.s=Math.min(motion.len,motion.s+motion.speed*dt);
        var k=motion.s/motion.len,ang=motion.a0+motion.da*k;
        S.pos.x=motion.cx+motion.r*Math.cos(ang);
        S.pos.y=motion.cy+motion.r*Math.sin(ang);
        S.pos.z=motion.z0+(motion.z1-motion.z0)*k;
        S.cmd.x=S.pos.x;S.cmd.y=S.pos.y;S.cmd.z=S.pos.z;
        push();
        window.__cncSpinDir=(Number(motion.da)<0)?1:-1;
        if(motion.z1<-0.05&&window.toolCarve){window.toolCarve(k,motion.a0,motion.da,motion.r,Math.abs(motion.z1));}
        if(k>=1){var cba=motion.cb;motion=null;if(cba)cba();}
      }else{
        var done=true;
        for(var key in motion.to){
          var target=motion.to[key],cur=S.pos[key],d=target-cur,step=motion.speed*dt;
          if(Math.abs(d)<=step){S.pos[key]=target;}
          else{S.pos[key]=cur+(d>0?step:-step);done=false;}
        }
        push();
        if(done){var cb=motion.cb;motion=null;if(cb)cb();}
      }
    }else if(motion){
      motion.last=ts;
    }
    if(ts-lastRender>70){lastRender=ts;render();}
  }

  function startLoop(){ if(!loopOn){loopOn=true;rafId=requestAnimationFrame(tick);} }
  function stopLoop(){ loopOn=false;if(rafId){cancelAnimationFrame(rafId);rafId=0;} }

  function openSim(){
    var el=$('cncSim');if(!el)return;
    var stage=$('cncSimStage'),scene=document.getElementById('toolMachineScene');
    if(scene&&stage&&scene.parentElement!==stage){
      scene.setAttribute('data-home-parent',scene.parentElement?scene.parentElement.id||'tool-demo-visual':'');
      window.__cncHomeParent=scene.parentElement;
      stage.appendChild(scene);
    }
    el.classList.add('show');el.setAttribute('aria-hidden','false');
    if(window.digitalTwinUser&&window.digitalTwinUser.role==='学生'&&typeof publishSharedRuntimeState==='function'){
      publishSharedRuntimeState({studentInCnc:true,studentStatus:'学生正在数控加工实操台操作',systemState:'学生实操中',systemHint:'学生正在进行数控加工实操'});
    }
    // 标题条（CNO / 页签 / 日期）并入数控窗口，做成照片里那种“窗口自带标题栏”的样子
    var tb=el.querySelector('.cnc-titlebar'),cons=el.querySelector('.cnc-console');
    if(tb&&cons&&tb.parentElement!==cons){cons.insertBefore(tb,cons.firstChild);}
    buildPad();buildArrowPad();buildBlueKeys();buildFuncGrid();buildHncFkeys();buildBlankRow();initExtras();
    renderProg();renderPane();render();
    if(window.pauseTwinScene)window.pauseTwinScene();
    setTimeout(function(){
      if(window.initToolSetter3D)window.initToolSetter3D();
      if(window.toolSetDoor)window.toolSetDoor(!!S.door);
      if(window.toolFitView)window.toolFitView();
      if(window.toolAxisLabels)window.toolAxisLabels(false);
      render();renderPane();
    },60);
    // 覆盖层展开后画布尺寸才最终确定，稍后再取景两次，避免机床被裁切或过近
    [220,600].forEach(function(ms){setTimeout(function(){
      if(!el.classList.contains('show'))return;
      if(window.initToolSetter3D)window.initToolSetter3D();
      if(window.toolFitView)window.toolFitView();
    },ms);});
    startLoop();
    if(!clockTimer){
      clockTimer=setInterval(function(){
        var d=new Date();
        var c=$('cncClock');
        if(c)c.textContent=(d.getMonth()+1)+'-'+d.getDate()+' '+d.toLocaleTimeString('zh-CN',{hour12:false});
      },1000);
    }
  }

  function closeSim(){
    var el=$('cncSim');if(!el)return;
    S.running=false;S.paused=false;motion=null;
    el.classList.remove('show');el.setAttribute('aria-hidden','true');
    if(window.digitalTwinUser&&window.digitalTwinUser.role==='学生'&&typeof publishSharedRuntimeState==='function'){
      publishSharedRuntimeState({studentInCnc:false,studentStatus:'学生已退出数控加工操作台',systemState:studentTaskActive?'实训进行中':'待启动',systemHint:studentTaskActive?'学生已退出操作台，实训任务仍保持开启':'等待实训任务下发'});
    }
    var scene=document.getElementById('toolMachineScene');
    if(scene&&window.__cncHomeParent){window.__cncHomeParent.appendChild(scene);}
    if(window.stopToolSetter3D)window.stopToolSetter3D();
    if(window.toolAxisLabels)window.toolAxisLabels(true);
    if(window.resumeTwinScene)window.resumeTwinScene();
    stopLoop();
    stopSnd();closeQuick();closeToolDlg();
  }

  window.openCncSim=openSim;
  window.closeCncSim=closeSim;
  // 面板可拖动：按住标题条就能把面板挪到旁边，松手自动重新取景，不再挡住机床
  (function initPanelDrag(){
    var el=$('cncSim');if(!el)return;
    var drag=null;
    function cons(){return el.querySelector('.cnc-console');}
    function refit(){try{if(!S.running&&!S.paused&&window.toolFitView)window.toolFitView();}catch(e){}}
    el.addEventListener('mousedown',function(e){
      var t=e.target;
      var tb=t&&t.closest?t.closest('.cnc-titlebar'):null;
      if(!tb||(t.closest&&t.closest('button')))return;
      var c=cons();if(!c)return;
      var r=c.getBoundingClientRect(),er=el.getBoundingClientRect();
      drag={c:c,dx:e.clientX-r.left,dy:e.clientY-r.top,ew:er.width,eh:er.height,w:r.width,h:r.height};
      c.style.left=(r.left-er.left)+'px';c.style.top=(r.top-er.top)+'px';c.style.right='auto';
      e.preventDefault();
    });
    window.addEventListener('mousemove',function(e){
      if(!drag)return;
      var l=Math.max(0,Math.min(drag.ew-drag.w-2,e.clientX-drag.dx));
      var t=Math.max(0,Math.min(drag.eh-drag.h-2,e.clientY-drag.dy));
      drag.c.style.left=l+'px';drag.c.style.top=t+'px';
    });
    window.addEventListener('mouseup',function(){
      if(!drag)return;
      drag=null;refit();
    });
    el.addEventListener('dblclick',function(e){
      var t=e.target;if(!(t&&t.closest&&t.closest('.cnc-titlebar')))return;
      var c=cons();if(!c)return;
      c.style.left='auto';c.style.right='14px';c.style.top='22px';refit();
    });
  })();

  document.addEventListener('click',function(e){
    var t=e.target;
    if(t&&t.id==='cncCloseBtn')closeSim();
    var ctab=t&&t.closest?t.closest('.cnc-ctab'):null;
    if(ctab){
      S.coordMode=ctab.getAttribute('data-coord');
      document.querySelectorAll('#cncSim .cnc-ctab').forEach(function(b){b.classList.toggle('active',b===ctab);});
      render();
      return;
    }
    var tab=t&&t.closest?t.closest('.cnc-tab'):null;
    if(tab){
      S.tab=tab.getAttribute('data-tab');
      document.querySelectorAll('#cncSim .cnc-tab').forEach(function(b){b.classList.toggle('active',b===tab);});
      renderPane();
      return;
    }
    var mode=t&&t.closest?t.closest('#cncModes .cnc-mode'):null;
    if(mode){setMode(mode.getAttribute('data-mode'));return;}
    var line=t&&t.closest?t.closest('.cnc-line'):null;
    if(line){
      S.line=Number(line.getAttribute('data-i'));
      S.running=false;S.paused=false;motion=null;
      renderProg();render();
      toast2('已定位到 '+PROG[S.line].n+'（任意行）');
      return;
    }
    if(t&&t.id==='cncDoorBtn'){toggleDoor();return;}
    if(t&&t.id==='cncGuardBtn'){toggleGuard();return;}
    if(t&&t.id==='cncPinBtn'){if(window.toolFitView)window.toolFitView();toast2('视角已复位');return;}
  },false);

  document.addEventListener('input',function(e){
    var t=e.target;
    if(!t)return;
    if(t.id==='cncFeedOvr'){S.feedOvr=Number(t.value);render();}
    else if(t.id==='cncSpOvr'){S.spOvr=Number(t.value);if(S.spindle)S.rpm=Math.round(3000*S.spOvr/100);render();}
  },false);

  // 实体键盘直接操作面板：字母 / 数字地址键、回车执行、退格删除、Esc 退出
  function onPanelKey(e){
    var el=$('cncSim');
    if(!el||!el.classList.contains('show'))return false;
    var tag=(e.target&&e.target.tagName)||'';
    if(tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT')return false;
    var k=e.key;
    if(k==='Escape'){closeSim();return true;}
    if(e.ctrlKey||e.altKey||e.metaKey)return false;
    if(k==='Enter'){hitKey('⏎');return true;}
    if(k==='Backspace'){hitKey('⌫');return true;}
    if(k==='Delete'){hitKey('取消');return true;}
    if(k===' '){hitKey('单位');return true;}
    if(k.length===1){
      var u=k.toUpperCase();
      if((u>='A'&&u<='Z')||(u>='0'&&u<='9')||u==='.'||u==='-'||u==='%'){hitKey(u);return true;}
    }
    return false;
  }
  document.addEventListener('keydown',function(e){
    if(onPanelKey(e))e.preventDefault();
  },false);
  // 焦点有时落在最外层页面上（Streamlit 的 iframe 结构），补一条转发桥，保证实体键盘一定生效
  try{
    var pw=window.parent;
    if(pw&&pw!==window&&pw.document&&!pw.__cncKeyBridge){
      pw.__cncKeyBridge=true;
      pw.addEventListener('keydown',function(ev){
        try{
          var c=new KeyboardEvent('keydown',{key:ev.key,code:ev.code,shiftKey:ev.shiftKey,ctrlKey:ev.ctrlKey,altKey:ev.altKey,metaKey:ev.metaKey,bubbles:true,cancelable:true});
          document.body.dispatchEvent(c);
          ev.preventDefault();
        }catch(err){}
      },true);
    }
  }catch(err){}

  // 三维视口：点击外壳开门，悬停显示手型
  document.addEventListener('pointerdown',function(e){
    var cv=e.target;
    if(!cv||cv.id!=='tool3DCanvas')return;
    window.__cncDown={x:e.clientX,y:e.clientY,t:Date.now()};
  },true);
  document.addEventListener('pointerup',function(e){
    var cv=e.target;
    if(!cv||cv.id!=='tool3DCanvas'||!window.__cncDown)return;
    var d=window.__cncDown;window.__cncDown=null;
    if(Math.hypot(e.clientX-d.x,e.clientY-d.y)>6)return;
    if(Date.now()-d.t>700)return;
    var r=cv.getBoundingClientRect();
    var nx=((e.clientX-r.left)/r.width)*2-1;
    var ny=-((e.clientY-r.top)/r.height)*2+1;
    // 点中防护门或机床外壳任意位置都能开 / 关门（门滑开后点原来的门洞也能关上）
    // 点中机床右侧操作面板 = 弹出交互卡；点中防护门 / 其它外壳 = 开 / 关门
    var hitScreen=window.toolPickScreen?window.toolPickScreen(nx,ny):false;
    if(hitScreen){openQuick();return;}
    var hitDoor=window.toolPickDoor?window.toolPickDoor(nx,ny):false;
    var hitShell=window.toolPickShell?window.toolPickShell(nx,ny):false;
    if(hitDoor||hitShell){toggleDoor();}
  },true);
  document.addEventListener('pointermove',function(e){
    var cv=e.target;
    if(!cv||cv.id!=='tool3DCanvas')return;
    if(cv.getAttribute('data-hover-ts')&&Date.now()-Number(cv.getAttribute('data-hover-ts'))<90)return;
    cv.setAttribute('data-hover-ts',String(Date.now()));
    var r=cv.getBoundingClientRect();
    var nx=((e.clientX-r.left)/r.width)*2-1;
    var ny=-((e.clientY-r.top)/r.height)*2+1;
    var over=(window.toolPickDoor&&window.toolPickDoor(nx,ny))||(window.toolPickShell&&window.toolPickShell(nx,ny))||(window.toolPickScreen&&window.toolPickScreen(nx,ny));
    cv.style.cursor=over?'pointer':'grab';
  },true);
})();
</script>

<script>
(function(){
  const LOGIN_ACCOUNTS = __DT_LOGIN_ACCOUNTS__;
  const mask = document.getElementById('dt-login-mask');
  const form = document.getElementById('dt-login-card');
  const error = document.getElementById('dt-login-error');
  if(!mask || !form) return;
  form.addEventListener('submit', function(event){
    event.preventDefault();
    const username = document.getElementById('dt-login-user').value.trim();
    const password = document.getElementById('dt-login-password').value;
    const account = LOGIN_ACCOUNTS[username];
    if(!account || account.password !== password){
      error.textContent = '账号或密码错误，请重新输入。';
      document.getElementById('dt-login-password').value = '';
      return;
    }
    if(window.registerPersonnelLogin && !window.registerPersonnelLogin(account.role)){
      error.textContent = account.role + '在线演示席位已满，请先退出其他登录窗口。';
      return;
    }
    window.digitalTwinUser = {username:username, role:account.role};
    window.__dtPersonnelLoginAt = new Date().toISOString();
    window.__dtPersonnelLoginName = username;
    applyDigitalTwinRole(account.role);
    mask.style.display = 'none';
    const brand = document.querySelector('.brand');
    if(brand && !document.getElementById('dt-current-role')){
      const role = document.createElement('span');
      role.id = 'dt-current-role';
      role.textContent = account.role + '已登录';
      brand.appendChild(role);
    }
    if(brand && !document.getElementById('dt-logout-btn')){
      const logout = document.createElement('button');
      logout.id = 'dt-logout-btn';
      logout.type = 'button';
      logout.textContent = '退出登录';
      logout.addEventListener('click',function(){
        if(window.logoutPersonnelSession)window.logoutPersonnelSession();
        window.digitalTwinUser = null;
        document.body.removeAttribute('data-login-role');
        const roleTag=document.getElementById('dt-current-role');if(roleTag)roleTag.remove();
        logout.remove();
        mask.style.display='flex';
        document.getElementById('dt-login-password').value='';
        error.textContent='已退出登录，请重新登录。';
      });
      brand.appendChild(logout);
    }
  });
})();
</script>

<script>
(function(){
window.applyDigitalTwinRole=function(role){
 var teacher=role==='教师';
 var dispatch=document.getElementById('dispatchTaskBtn');
 var update=document.getElementById('teacherResourceUpdateBtn');
 if(dispatch){
  dispatch.classList.toggle('role-disabled',!teacher);
  dispatch.setAttribute('aria-disabled',teacher?'false':'true');
  dispatch.title=teacher?'教师可下发实训任务':'学生账号无权下发实训任务';
  dispatch.textContent=teacher?'⇧ 实训任务下发':'⇧ 实训任务下发（仅教师）';
 }
 if(update)update.style.display=teacher?'inline-block':'none';
 var practicalBtn=document.getElementById('studentPracticalEntryBtn');
 if(practicalBtn)practicalBtn.style.display=teacher?'none':'inline-flex';
 var connectBtn=document.getElementById('studentConnectBtn');
 if(connectBtn)connectBtn.style.display=teacher?'inline-flex':'none';
 document.body.setAttribute('data-login-role',teacher?'teacher':'student');
 // 本次应用页面首次登录时统一开启空白成绩会话，并通过共享状态广播给教师端和学生端。
 // 同一页面内切换教师/学生身份时不重复清空，避免学生登录覆盖教师刚开始的本轮数据。
 if(!window.__dtStudentSessionInitialized){
  window.__dtStudentSessionInitialized=true;
  studentSessionResetAt=Date.now();
  studentTaskActive=false;studentTaskId='';studentTaskStartedAt=0;
  studentRecords=new Map();pendingPracticalRecords=new Map();studentIdSubmitKey='';selectedStudentId='';
  try{localStorage.removeItem(classroomStudentSyncKey);}catch(e){}
  publishSharedStudentState();
 }
 // 教师和学生登录时都恢复同一份共享任务、成绩及运行状态。
 loadClassroomSharedState();
 if(teacher){
  resetDevicesToOriginalState();
 }
 if(window.renderTeacherResources)window.renderTeacherResources();
};
window.openResourceUpdate=function(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='教师'){toast('仅教师可以更新教学资源');return;}
 var mask=document.getElementById('resourceUpdateMask');
 if(mask)mask.classList.add('show');
};
window.closeResourceUpdate=function(event){
 if(event&&event.target&&event.target.id!=='resourceUpdateMask')return;
 var mask=document.getElementById('resourceUpdateMask');
 if(mask)mask.classList.remove('show');
};
window.closeResourcePreview=function(event){
 if(event&&event.target&&event.target.id!=='resourcePreviewMask')return;
 var mask=document.getElementById('resourcePreviewMask');
 if(mask)mask.classList.remove('show');
};
window.readDemoResourceItems=function(){
 var key='dt_demo_teaching_resources',items=[];
 try{items=JSON.parse(localStorage.getItem(key)||'[]');}catch(e){items=[];}
 if(!Array.isArray(items))items=[];
 // iframe 被重新创建或浏览器限制本地存储时，尝试从当前标签页的 window.name 恢复。
 if(!items.length){
  try{
   var raw=window.name||'';
   var prefix='DT_DEMO_RESOURCES:';
   if(raw.indexOf(prefix)===0){
    var saved=JSON.parse(raw.slice(prefix.length));
    if(Array.isArray(saved))items=saved;
   }
  }catch(e){}
 }
 return items;
};
window.writeDemoResourceItems=function(items){
 var key='dt_demo_teaching_resources',saved=JSON.stringify(Array.isArray(items)?items:[]);
 var localSaved=false;
 try{localStorage.setItem(key,saved);localSaved=true;}catch(e){}
 // window.name 随当前浏览器标签页保留，作为单人演示的本地备用存储。
 try{window.name='DT_DEMO_RESOURCES:'+saved;}catch(e){}
 return localSaved||!!window.name;
};
window.renderTeacherResources=function(){
 var list=document.getElementById('teacherResourceList');
 if(!list)return;
 var items=window.readDemoResourceItems();
 list.innerHTML='';
 if(!items.length){
  var empty=document.createElement('div');empty.className='teacher-resource-item';
  empty.textContent='暂无教师发布的教学资源';list.appendChild(empty);return;
 }
 items.slice().reverse().forEach(function(item){
  var card=document.createElement('div');card.className='teacher-resource-item';
  var info=document.createElement('div');info.style.minWidth='0';
  var name=document.createElement('b');name.textContent=item.title||item.name||'未命名资源';
  var meta=document.createElement('small');meta.textContent=' · '+(item.ext||'文件')+' · 模拟资源';
  info.appendChild(name);info.appendChild(meta);
  var actions=document.createElement('div');actions.style.display='flex';actions.style.gap='5px';
  var view=document.createElement('button');view.type='button';view.textContent='查看';
  view.style.cssText='padding:5px 8px;border:1px solid #20b8c7;background:#0b5264;color:#dffaff;border-radius:4px;cursor:pointer;font-size:9px';
  view.addEventListener('click',function(){window.openResourcePreview(item.id);});
  actions.appendChild(view);
  if(window.digitalTwinUser&&window.digitalTwinUser.role==='教师'){
   var del=document.createElement('button');del.type='button';del.textContent='删除';
   del.style.cssText='padding:5px 8px;border:1px solid #a65b65;background:#512b37;color:#ffe5e8;border-radius:4px;cursor:pointer;font-size:9px';
   del.addEventListener('click',function(){
    var now=window.readDemoResourceItems().filter(function(x){return x.id!==item.id;});
    if((item.ext||'').toLowerCase()==='mp4')window.deleteDemoResourceVideo(item.id).catch(function(){});
    window.writeDemoResourceItems(now);
    window.renderTeacherResources();toast('已从模拟资源列表移除');
   });actions.appendChild(del);
  }
  card.appendChild(info);card.appendChild(actions);list.appendChild(card);
 });
};
window.openDemoResourceDB=function(){
 return new Promise(function(resolve,reject){
  if(!window.indexedDB){reject(new Error('浏览器不支持本地视频存储'));return;}
  var req=indexedDB.open('DT_DemoTeachingResources',1);
  req.onupgradeneeded=function(){var db=req.result;if(!db.objectStoreNames.contains('videos'))db.createObjectStore('videos',{keyPath:'id'});};
  req.onsuccess=function(){resolve(req.result);};
  req.onerror=function(){reject(req.error||new Error('打开本地视频库失败'));};
 });
};
window.saveDemoResourceVideo=function(id,file){
 return window.openDemoResourceDB().then(function(db){
  return new Promise(function(resolve,reject){
   var tx=db.transaction('videos','readwrite');
   tx.objectStore('videos').put({id:id,blob:file,name:file.name,type:file.type||'video/mp4'});
   tx.oncomplete=function(){db.close();resolve(true);};
   tx.onerror=function(){db.close();reject(tx.error||new Error('保存视频失败'));};
   tx.onabort=function(){db.close();reject(tx.error||new Error('保存视频失败'));};
  });
 });
};
window.getDemoResourceVideo=function(id){
 return window.openDemoResourceDB().then(function(db){
  return new Promise(function(resolve,reject){
   var req=db.transaction('videos','readonly').objectStore('videos').get(id);
   req.onsuccess=function(){var record=req.result;db.close();resolve(record||null);};
   req.onerror=function(){db.close();reject(req.error||new Error('读取视频失败'));};
  });
 });
};
window.deleteDemoResourceVideo=function(id){
 return window.openDemoResourceDB().then(function(db){
  return new Promise(function(resolve,reject){
   var tx=db.transaction('videos','readwrite');tx.objectStore('videos').delete(id);
   tx.oncomplete=function(){db.close();resolve(true);};
   tx.onerror=function(){db.close();reject(tx.error||new Error('删除视频失败'));};
  });
 });
};
window.openResourcePreview=function(id){
 var items=window.readDemoResourceItems(),item=items.find(function(x){return x.id===id;});
 if(!item)return;
 var body=document.getElementById('resourcePreviewBody'),title=document.getElementById('resourcePreviewTitle');
 if(title)title.textContent=item.title||item.name||'教学资源预览';
 if(body){
  body.innerHTML='';
  var ext=(item.ext||'').toLowerCase();
  if(ext==='mp4'){
   var loading=document.createElement('div');loading.className='resource-preview-sheet';loading.textContent='正在读取本地视频，请稍候……';body.appendChild(loading);
   window.getDemoResourceVideo(item.id).then(function(record){
    if(!record||!record.blob){loading.textContent='未找到该视频的本地文件内容。请教师重新选择并发布此 MP4 文件，然后再切换学生账号查看。';return;}
    var url=URL.createObjectURL(record.blob);
    var wrap=document.createElement('div');wrap.className='resource-preview-sheet';
    var tag=document.createElement('div');tag.className='resource-preview-tag';tag.textContent='MP4 · 本地视频预览';
    var heading=document.createElement('h2');heading.textContent=item.title||item.name||'教学视频';
    var video=document.createElement('video');video.controls=true;video.preload='metadata';video.src=url;
    video.style.cssText='display:block;width:100%;max-height:62vh;margin:18px auto;background:#000;border-radius:8px';
    video.onerror=function(){loading.textContent='浏览器无法解码该 MP4。请确认视频采用浏览器支持的 H.264/AAC 编码。';};
    var info=document.createElement('p');info.textContent='文件：'+(item.name||'')+'　大小：'+(item.size||'');
    wrap.appendChild(tag);wrap.appendChild(heading);wrap.appendChild(video);wrap.appendChild(info);
    if(body.contains(loading))body.replaceChild(wrap,loading);
    video.load();
   }).catch(function(err){loading.textContent='读取本地视频失败：'+(err&&err.message?err.message:'未知错误');});
  }else{
   var panel=document.createElement('div');panel.className='resource-preview-sheet';
   var tag=document.createElement('div');tag.className='resource-preview-tag';tag.textContent=(item.ext||'文件').toUpperCase()+' · 模拟预览';
   var heading=document.createElement('h2');heading.textContent=item.title||item.name||'教学资源';
   var desc=document.createElement('p');desc.textContent='这是平台内的教学资源模拟展示页面，当前显示文件信息与示意内容。';
   var line=document.createElement('div');line.className='resource-preview-line';
   var info=document.createElement('div');info.className='resource-preview-info';
   info.textContent='文件名称：'+(item.name||'未命名文件')+'\\n文件类型：'+(item.ext||'未知')+'\\n文件大小：'+(item.size||'未知')+'\\n发布时间：'+(item.date||'刚刚');
   var note=document.createElement('div');note.className='resource-preview-note';note.textContent='教学内容示意区｜用于课堂演示和资源目录展示。';
   panel.appendChild(tag);panel.appendChild(heading);panel.appendChild(desc);panel.appendChild(line);panel.appendChild(info);panel.appendChild(note);body.appendChild(panel);
  }
 }
 var mask=document.getElementById('resourcePreviewMask');if(mask)mask.classList.add('show');
};
window.submitResourceUpdate=function(){
 if(!window.digitalTwinUser||window.digitalTwinUser.role!=='教师'){toast('仅教师可以更新教学资源');return;}
 var input=document.getElementById('resourceDemoFile'),titleInput=document.getElementById('resourceDisplayName');
 var file=input&&input.files&&input.files[0];if(!file){toast('请先选择电脑中的文件');return;}
 var ext=(file.name.split('.').pop()||'文件').toLowerCase();
 var item={id:'res_'+Date.now()+'_'+Math.random().toString(36).slice(2,8),title:(titleInput.value||'').trim()||file.name,name:file.name,ext:ext,size:file.size>=1048576?(file.size/1048576).toFixed(2)+' MB':Math.max(1,Math.round(file.size/1024))+' KB',date:new Date().toLocaleString()};
 var save=ext==='mp4'?window.saveDemoResourceVideo(item.id,file):Promise.resolve(true);
 save.then(function(){
  var items=window.readDemoResourceItems();items.push(item);
  if(!window.writeDemoResourceItems(items)){toast('本地模拟记录保存失败，请检查浏览器设置');return;}
  if(input)input.value='';if(titleInput)titleInput.value='';
  window.closeResourceUpdate();window.renderTeacherResources();toast('教学资源模拟发布成功，学生端可在本机读取并播放');
 }).catch(function(err){toast('视频保存失败：'+(err&&err.message?err.message:'请检查浏览器存储空间'));});
};
window.addEventListener('storage',function(e){if(e.key==='dt_demo_teaching_resources')window.renderTeacherResources();});
window.addEventListener('pageshow',function(){window.renderTeacherResources();});
window.renderTeacherResources();
})();
</script>

<style>
#personnelPanelMask{display:none;position:absolute;z-index:120;inset:0;padding:76px 3vw 24px;background:rgba(0,8,16,.86);backdrop-filter:blur(8px);align-items:center;justify-content:center}
#personnelPanelMask.show{display:flex}
#personnelPanel{width:min(1280px,96vw);height:min(900px,92vh);min-height:540px;display:flex;flex-direction:column;overflow:hidden;border:1px solid rgba(31,219,226,.58);background:linear-gradient(145deg,rgba(7,35,49,.98),rgba(3,17,28,.98));box-shadow:0 0 42px rgba(0,205,220,.18),inset 0 0 30px rgba(0,120,145,.08);color:#d9faff}
.personnel-head{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:17px 20px;border-bottom:1px solid rgba(38,211,221,.28);background:linear-gradient(90deg,rgba(0,118,137,.18),transparent)}
.personnel-head h2{margin:0;font-size:17px;letter-spacing:1px;color:#dffcff}.personnel-head small{display:block;margin-top:5px;font-size:9px;color:#67b9c4;letter-spacing:1px}
.personnel-close{width:34px;height:34px;border:1px solid rgba(31,219,226,.45);background:rgba(0,90,110,.22);color:#cfffff;font-size:19px;cursor:pointer}
.personnel-meta{display:flex;gap:9px;flex-wrap:wrap;padding:12px 20px 0}
.personnel-chip{padding:6px 10px;border:1px solid rgba(35,190,204,.25);background:rgba(6,54,68,.38);font-size:10px;color:#8edce3}
.personnel-chip b{color:#d9ffff;font-size:13px;margin-right:4px}
.personnel-list-area{padding:12px 20px 0;min-height:0;display:flex;flex-direction:column;flex:1}
.personnel-list-title{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:8px;color:#aeeef2;font-size:12px}
.personnel-filters{display:flex;gap:6px;flex-wrap:wrap}
.personnel-filters button{padding:6px 11px;border:1px solid rgba(31,190,205,.3);background:rgba(5,45,59,.5);color:#83cbd3;font-size:10px;cursor:pointer}
.personnel-filters button.active{border-color:#24dce2;background:rgba(0,155,170,.25);color:#e3ffff;box-shadow:0 0 10px rgba(0,220,230,.12)}
.personnel-table-wrap{min-height:130px;max-height:310px;overflow:auto;border:1px solid rgba(36,178,193,.24);scrollbar-width:thin;scrollbar-color:#176477 transparent}
.personnel-table{width:100%;border-collapse:collapse;min-width:650px;font-size:11px}
.personnel-table th{position:sticky;top:0;z-index:1;padding:10px 12px;text-align:left;background:#0b3544;color:#8bdde3;font-weight:600;white-space:nowrap}
.personnel-table td{padding:9px 12px;border-top:1px solid rgba(44,139,153,.15);color:#b9dce1;white-space:nowrap}
.personnel-table tbody tr{cursor:pointer;background:rgba(5,27,39,.42);transition:background .15s}
.personnel-table tbody tr.person-teacher{background:rgba(214,126,43,.10)}
.personnel-table tbody tr.person-student{background:rgba(35,112,210,.10)}
.personnel-table tbody tr.person-teacher:hover,.personnel-table tbody tr.person-teacher.selected{background:rgba(220,125,39,.25)}
.personnel-table tbody tr.person-student:hover,.personnel-table tbody tr.person-student.selected{background:rgba(45,125,225,.25)}
.personnel-table tbody tr.person-teacher.selected td:first-child{box-shadow:inset 3px 0 #ffad55;color:#ffe0bd}
.personnel-table tbody tr.person-student.selected td:first-child{box-shadow:inset 3px 0 #55aaff;color:#d5eaff}
.personnel-type-tag{display:inline-block;min-width:42px;padding:3px 7px;border-radius:3px;text-align:center;font-size:10px;font-weight:600}
.personnel-type-tag.teacher{color:#ffc078;border:1px solid rgba(255,173,85,.48);background:rgba(214,126,43,.20)}
.personnel-type-tag.student{color:#9bcaff;border:1px solid rgba(85,170,255,.48);background:rgba(35,112,210,.20)}
.personnel-detail-head.teacher-profile h3{color:#ffc078}
.personnel-detail-head.student-profile h3{color:#9bcaff}
.personnel-status{display:inline-flex;align-items:center;gap:6px;color:#a6b9bf}.personnel-status:before{content:"";width:6px;height:6px;border-radius:50%;background:#70848a}
.personnel-status.online{color:#54e3b8}.personnel-status.online:before{background:#34e5aa;box-shadow:0 0 7px #34e5aa}
.personnel-detail-area{padding:13px 20px 18px;overflow:auto;min-height:180px;max-height:40%;border-top:1px solid rgba(36,178,193,.24);background:rgba(1,14,24,.28)}
.personnel-detail-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:11px}
.personnel-detail-head h3{margin:0;color:#d8fbff;font-size:14px}.personnel-detail-head small{color:#5ebac4;font-size:9px}
.personnel-detail-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.personnel-field{min-width:0;padding:9px 10px;border:1px solid rgba(37,169,185,.2);background:rgba(7,47,61,.35)}
.personnel-field label{display:block;margin-bottom:6px;color:#67aeba;font-size:9px}.personnel-field strong{display:block;color:#d5f5f7;font-size:11px;font-weight:500;overflow-wrap:anywhere;line-height:1.6}
.personnel-ability{margin-top:10px;padding:11px 12px;border:1px solid rgba(35,190,204,.25);background:linear-gradient(100deg,rgba(0,99,116,.17),rgba(4,31,44,.5))}
.personnel-ability h4{margin:0 0 9px;color:#83e5e7;font-size:11px;letter-spacing:.5px}
.personnel-ability-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.personnel-ability-item{padding:9px 10px;background:rgba(4,24,35,.5);border-left:2px solid #24d7bd}
.personnel-ability-item.weak{border-left-color:#e9b65e}
.personnel-ability-item b{display:block;margin-bottom:5px;color:#9fe9d8;font-size:10px}
.personnel-ability-item.weak b{color:#f0c77e}
.personnel-ability-item p{margin:0;color:#a9cbd0;font-size:10px;line-height:1.7}
.personnel-demo-note{margin-top:8px;color:#648f99;font-size:9px;line-height:1.6}

.personnel-radar-card{margin-top:12px;padding:12px 14px 10px;border:1px solid rgba(35,190,204,.27);background:linear-gradient(135deg,rgba(8,47,63,.78),rgba(4,24,38,.78));}
.personnel-radar-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:4px}
.personnel-radar-head h4{margin:0;color:#83e5e7;font-size:12px;letter-spacing:1px}
.personnel-radar-head span{font-size:9px;color:#669ba5}
.personnel-radar-svg{display:block;width:100%;height:auto;max-height:300px;overflow:visible}
.personnel-radar-grid{fill:none;stroke:rgba(132,193,204,.25);stroke-width:1;stroke-dasharray:4 4}
.personnel-radar-axis{stroke:rgba(132,193,204,.25);stroke-width:1}
.personnel-radar-area{fill:rgba(126,105,235,.35);stroke:#a99aff;stroke-width:2}
.personnel-radar-point{fill:#d4caff;stroke:#8d7bfa;stroke-width:1}
.personnel-radar-label{fill:#b8dce2;font-size:10px;text-anchor:middle;dominant-baseline:middle}
.personnel-radar-note{margin:2px 0 0;text-align:center;color:#648f99;font-size:9px;line-height:1.6}
@media(max-width:850px){.personnel-radar-svg{max-height:250px}}

@media(max-width:850px){#personnelPanelMask{padding:48px 8px 10px}.personnel-head,.personnel-list-area,.personnel-detail-area{padding-left:12px;padding-right:12px}.personnel-detail-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.personnel-detail-area{max-height:46%}.personnel-table-wrap{max-height:260px}}
@media(max-width:520px){.personnel-ability-grid{grid-template-columns:1fr}.personnel-list-title{align-items:flex-start;flex-direction:column}}
</style>
<div id="personnelPanelMask" onclick="if(event.target===this)closePersonnelPanel()">
 <section id="personnelPanel" role="dialog" aria-modal="true" aria-label="人员属性面板">
  <header class="personnel-head">
   <div><h2>人员属性面板</h2><small>PERSONNEL PROFILE · INTELLIGENT TRAINING CENTER</small></div>
   <button class="personnel-close" type="button" onclick="closePersonnelPanel()">×</button>
  </header>
  <div class="personnel-meta">
   <span class="personnel-chip"><b>05</b>位教师</span>
   <span class="personnel-chip"><b>40</b>位学生</span>
   <span class="personnel-chip">人员属性档案 · 不含考核打分</span>
  </div>
  <div class="personnel-list-area">
   <div class="personnel-list-title"><span>人员列表 / 点击人员查看下方个人属性</span>
    <div class="personnel-filters">
     <button type="button" class="active" data-person-filter="all" onclick="filterPersonnel('all',this)">全部人员 45</button>
     <button type="button" data-person-filter="teacher" onclick="filterPersonnel('teacher',this)">教师 05</button>
     <button type="button" data-person-filter="student" onclick="filterPersonnel('student',this)">学生 40</button>
    </div>
   </div>
   <div class="personnel-table-wrap">
    <table class="personnel-table">
     <thead><tr><th>人员类型</th><th>姓名</th><th>编号</th><th>所属班级 / 负责班级</th><th>在线状态</th></tr></thead>
     <tbody id="personnelTableBody"></tbody>
    </table>
   </div>
  </div>
  <div class="personnel-detail-area" id="personnelDetailArea">
   <div class="personnel-detail-head"><h3>个人属性详情</h3><small>PROFILE DETAILS</small></div>
   <div id="personnelDetailContent"></div>
  </div>
 </section>
</div>
<script>
(function(){
 var currentFilter='all',selectedId='student-01';
 var studentNames=['张晨','李昊','王宇','刘洋','陈浩','杨帆','赵磊','黄杰','周宁','吴越','徐凯','孙涛','马骏','朱琳','胡悦','郭鑫','何敏','高远','林峰','罗婷','郑凯','梁静','谢雨','宋阳','唐欣','许博','韩雪','冯超','邓佳','曹睿','彭程','曾妍','肖航','田甜','董浩','袁梦','潘越','于航','蒋宁','蔡文'];
 var teacherNames=['陈老师','王老师','刘老师','赵老师','周老师'];
 var classes=['数控技术一班','数控技术二班','智能制造一班','智能制造二班'];
 var stations=['工位01','工位02','工位03','工位04','工位05','工位06','工位07'];
 var projects=['数控铣削基础加工','工件装夹与定位实训','数控程序编制与仿真','刀具安装及对刀实训','零件加工质量检查'];
 var strengths=['能够按步骤完成设备开机前检查，工件定位意识较好。','熟悉常用装夹流程，操作顺序清晰。','刀具选择与装入流程较熟练，能关注刀具状态。','能够识读基础加工程序，理解常用坐标指令。','加工过程观察较细致，能主动检查工件状态。'];
 var weaknesses=['程序设置前的坐标系确认还不够稳定，需要加强复核。','装夹完成后对夹紧状态的二次确认还不够充分。','对刀后缺少复核步骤，建议加强刀长与坐标检查。','加工结束后的尺寸与表面质量检查还不够系统。','安全检查步骤偶有遗漏，需要形成固定检查顺序。'];
 var people=[];
 for(var t=0;t<5;t++){
  people.push({id:'teacher-'+(t+1),type:'教师',name:teacherNames[t],code:'T'+String(t+1).padStart(3,'0'),className:classes[t%4]+'、'+classes[(t+1)%4],range:stations[t]+'—'+stations[Math.min(6,t+2)],todo:['待确认实训任务下发','待查看学生实训进度','待处理设备巡检事项','待复核教学资源发布','待跟进学生实操记录'][t],login:'暂无登录记录'});
 }
 for(var i=0;i<40;i++){
  people.push({id:'student-'+String(i+1).padStart(2,'0'),type:'学生',name:studentNames[i],code:'2026'+String(i+1).padStart(3,'0'),className:classes[Math.floor(i/10)],device:'CNC-SIM-student-'+String(i+1).padStart(2,'0'),station:stations[i%7],project:projects[i%projects.length],login:'暂无登录记录',strength:strengths[i%strengths.length],weakness:weaknesses[i%weaknesses.length]});
 }
 function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
 var presenceKey='dt_classroom_shared_state_v1_personnel_presence',sessionsKey=presenceKey+'_sessions',presence={},presenceAt=0;
 var presenceChannel=null,presenceTimer=null;
 var tabId='';
 try{tabId=sessionStorage.getItem('dt_personnel_tab_session_v1')||'';if(!tabId){tabId='tab-'+Date.now()+'-'+Math.random().toString(36).slice(2);sessionStorage.setItem('dt_personnel_tab_session_v1',tabId);}}catch(e){tabId='tab-'+Date.now()+'-'+Math.random().toString(36).slice(2);}
 try{if('BroadcastChannel' in window)presenceChannel=new BroadcastChannel('dt-classroom-personnel-presence-v1');}catch(e){}
 function readSessions(){
  try{var data=JSON.parse(localStorage.getItem(sessionsKey)||'[]');return Array.isArray(data)?data:[];}catch(e){return [];}
 }
 function cleanSessions(list,now){
  return (list||[]).filter(function(x){return x&&x.id&&['教师','学生'].indexOf(x.role)>=0&&people.some(function(p){return p.id===x.personId&&p.type===x.role;})&&now-Number(x.lastSeen||0)<60000;});
 }
 function buildPresence(list){
  var next={};people.forEach(function(p){next[p.id]={online:false,lastLogin:''};});
  list.forEach(function(x){next[x.personId]={online:true,lastLogin:x.loginAt||''};});
  presence=next;
 }
 function applyPresence(payload){
  if(!payload||!payload.presence||Number(payload.at||0)<presenceAt)return;
  presenceAt=Number(payload.at||Date.now());presence=payload.presence;
  renderList();renderDetail();
 }
 function publishPresence(){
  var payload={type:'personnel-presence',presence:presence,at:Date.now()};
  presenceAt=payload.at;
  try{localStorage.setItem(presenceKey,JSON.stringify(payload));}catch(e){}
  if(presenceChannel)try{presenceChannel.postMessage(payload);}catch(e){}
  renderList();renderDetail();
 }
 function saveSessions(list){
  var now=Date.now(),valid=cleanSessions(list,now);
  buildPresence(valid);
  try{localStorage.setItem(sessionsKey,JSON.stringify(valid));}catch(e){}
  publishPresence();
  return valid;
 }
 function loadPresence(){
  var now=Date.now(),valid=cleanSessions(readSessions(),now);
  saveSessions(valid);
 }
 window.registerPersonnelLogin=function(role){
  if(role!=='教师'&&role!=='学生')return false;
  var now=Date.now(),list=cleanSessions(readSessions(),now),existing=list.find(function(x){return x.id===tabId;});
  var person=existing&&existing.role===role?people.find(function(p){return p.id===existing.personId;}):null;
  if(!person){
   list=list.filter(function(x){return x.id!==tabId;});
   var used=list.filter(function(x){return x.role===role;}).map(function(x){return x.personId;});
   var candidates=people.filter(function(p){return p.type===role&&used.indexOf(p.id)<0;});
   if(!candidates.length)return false;
   person=candidates[Math.floor(Math.random()*candidates.length)];
  }
  list=list.filter(function(x){return x.id!==tabId;});
  list.push({id:tabId,role:role,personId:person.id,loginAt:existing&&existing.role===role?existing.loginAt:new Date().toISOString(),lastSeen:now});
  saveSessions(list);
  return true;
 };
 window.logoutPersonnelSession=function(){
  var list=readSessions().filter(function(x){return x.id!==tabId;});
  saveSessions(list);
 };
 function presenceHeartbeat(){
  var now=Date.now(),raw=readSessions(),list=cleanSessions(raw,now),own=list.find(function(x){return x.id===tabId;});
  if(own){
   // 仅续期本窗口会话，不重绘人员表格，也不广播无变化的在线状态。
   own.lastSeen=now;try{localStorage.setItem(sessionsKey,JSON.stringify(list));}catch(e){}
  }else if(list.length!==raw.length){saveSessions(list);}
 }
 window.addEventListener('storage',function(e){
  if(e.key===sessionsKey){
   var list=cleanSessions(readSessions(),Date.now()),next={};
   people.forEach(function(p){next[p.id]={online:false,lastLogin:''};});
   list.forEach(function(x){next[x.personId]={online:true,lastLogin:x.loginAt||''};});
   // 续期事件不改变在线人员时不触发DOM重建，避免人员面板周期性闪动。
   if(JSON.stringify(next)!==JSON.stringify(presence)){buildPresence(list);publishPresence();}
  }else if(e.key===presenceKey&&e.newValue){try{applyPresence(JSON.parse(e.newValue));}catch(err){}}
 });
 if(presenceChannel)presenceChannel.onmessage=function(e){applyPresence(e.data);};
 loadPresence();
 presenceTimer=setInterval(presenceHeartbeat,10000);
 window.addEventListener('pagehide',function(){try{window.logoutPersonnelSession();}catch(e){}});
 window.addEventListener('beforeunload',function(){try{window.logoutPersonnelSession();}catch(e){}});
 function isOnline(person){return !!(presence[person.id]&&presence[person.id].online);}
 function loginText(person){
  var item=presence[person.id];
  return item&&item.lastLogin?new Date(item.lastLogin).toLocaleString('zh-CN',{hour12:false}):'暂无登录记录';
 }
 function filtered(){return people.filter(function(p){return currentFilter==='all'||(currentFilter==='teacher'&&p.type==='教师')||(currentFilter==='student'&&p.type==='学生');});}
 function displayPersonName(p){return p.type==='学生'?(String(p.name||'同学').slice(0,1)+'同学'):p.name;}
 function renderList(){
  var body=document.getElementById('personnelTableBody');if(!body)return;
  body.innerHTML=filtered().map(function(p){
   var online=isOnline(p),kind=p.type==='教师'?'teacher':'student';
   return '<tr data-person-id="'+esc(p.id)+'" class="person-'+kind+' '+(p.id===selectedId?'selected':'')+'" onclick="selectPersonnel(\''+esc(p.id)+'\')"><td><span class="personnel-type-tag '+kind+'">'+p.type+'</span></td><td>'+esc(displayPersonName(p))+'</td><td>'+esc(p.code)+'</td><td>'+esc(p.className)+'</td><td><span class="personnel-status '+(online?'online':'')+'">'+(online?'在线':'离线')+'</span></td></tr>';
  }).join('');
 }
 function field(label,value){return '<div class="personnel-field"><label>'+esc(label)+'</label><strong>'+esc(value||'--')+'</strong></div>';}
 function renderQualityRadar(p){
  var labels=p.type==='教师'
   ?['文体活动类学分','师德成长类学分','教学技能类学分','教研创新类学分','公益服务类学分','工作履历类学分','实践培训类学分']
   :['缺陷识别能力','目标检测能力','深度感知能力','模型调优能力','数据标注能力','虚实联动能力','工程实操能力'];
  var hash=0;String(p.code||p.id).split('').forEach(function(c){hash=(hash*31+c.charCodeAt(0))>>>0;});
  var values=labels.map(function(_,i){return 48+((hash>>>((i%4)*5))+i*13)%45;});
  var cx=240,cy=158,r=94,step=Math.PI*2/7,angles=labels.map(function(_,i){return -Math.PI/2+i*step;});
  function xy(radius,i){return [cx+Math.cos(angles[i])*radius,cy+Math.sin(angles[i])*radius];}
  function polygon(radius){return labels.map(function(_,i){var q=xy(radius,i);return q[0].toFixed(1)+','+q[1].toFixed(1);}).join(' ');}
  var rings=[25,50,75,100].map(function(v){return '<polygon class="personnel-radar-grid" points="'+polygon(r*v/100)+'"/>';}).join('');
  var axes=labels.map(function(_,i){var q=xy(r,i);return '<line class="personnel-radar-axis" x1="'+cx+'" y1="'+cy+'" x2="'+q[0].toFixed(1)+'" y2="'+q[1].toFixed(1)+'"/>';}).join('');
  var data=values.map(function(v,i){var q=xy(r*v/100,i);return q[0].toFixed(1)+','+q[1].toFixed(1);}).join(' ');
  var points=values.map(function(v,i){var q=xy(r*v/100,i);return '<circle class="personnel-radar-point" cx="'+q[0].toFixed(1)+'" cy="'+q[1].toFixed(1)+'" r="3.2"/>';}).join('');
  var texts=labels.map(function(label,i){var q=xy(137,i);return '<text class="personnel-radar-label" x="'+q[0].toFixed(1)+'" y="'+q[1].toFixed(1)+'">'+esc(label)+'</text>';}).join('');
  return '<section class="personnel-radar-card"><div class="personnel-radar-head"><h4>素质发展画像</h4><span>SEVEN-DIMENSION PROFILE</span></div><svg class="personnel-radar-svg" viewBox="0 0 480 316" role="img" aria-label="'+esc(p.name)+'素质发展七维画像">'+rings+axes+'<polygon class="personnel-radar-area" points="'+data+'"/>'+points+texts+'</svg><p class="personnel-radar-note">七个维度：'+(p.type==='教师'?'教师发展与教学实践方向':'学生综合素质与成长方向')+'。当前为演示画像数据，不作为正式学分或考核成绩。</p></section>';
 }
 function renderDetail(){
  var p=people.find(function(x){return x.id===selectedId;});
  var box=document.getElementById('personnelDetailContent');if(!p||!box)return;
  var online=isOnline(p),html='';
  if(p.type==='学生'){
   html='<div class="personnel-detail-head"><h3>'+esc(p.name)+' <span style="color:#59cbd4;font-size:10px;font-weight:400">'+esc(p.code)+'</span></h3><small>STUDENT PROFILE</small></div><div class="personnel-detail-grid">'+
    field('姓名',displayPersonName(p))+field('学号',p.code)+field('绑定实训设备',p.device)+field('所属班级',p.className)+field('当前工位',p.station)+field('在线状态',online?'在线':'离线')+field('正在进行的实训项目',p.project)+field('登录时间',loginText(p))+
    '</div>'+renderQualityRadar(p)+'<div class="personnel-ability"><h4>能力评估 / CAPABILITY OBSERVATION</h4><div class="personnel-ability-grid"><div class="personnel-ability-item"><b>擅长的地方</b><p>'+esc(p.strength)+'</p></div><div class="personnel-ability-item weak"><b>薄弱 / 做得不到位的地方</b><p>'+esc(p.weakness)+'</p></div></div><div class="personnel-demo-note">说明：在线状态按当前浏览器内的模拟登录会话数量分配随机人员，退出登录后对应人员离线；跨电脑共享需接入统一服务端。能力描述为演示档案，不展示考核分数。</div></div>';
  }else{
   html='<div class="personnel-detail-head"><h3>'+esc(p.name)+' <span style="color:#59cbd4;font-size:10px;font-weight:400">'+esc(p.code)+'</span></h3><small>TEACHER PROFILE</small></div><div class="personnel-detail-grid">'+
    field('姓名',p.name)+field('工号',p.code)+field('负责班级',p.className)+field('管辖工位范围',p.range)+field('在线状态',online?'在线':'离线')+field('待处理事项',p.todo)+field('登录时间',loginText(p))+
    '</div>'+'<div class="personnel-demo-note">教师在线状态按当前浏览器内的模拟登录会话数量分配随机人员，退出登录后对应人员离线；跨电脑共享需接入统一服务端。</div>';
  }
  box.innerHTML=html;
 }
 window.filterPersonnel=function(filter,btn){currentFilter=filter;document.querySelectorAll('[data-person-filter]').forEach(function(b){b.classList.toggle('active',b===btn);});if(!filtered().some(function(p){return p.id===selectedId;}))selectedId=filtered().length?filtered()[0].id:'';renderList();renderDetail();};
 window.selectPersonnel=function(id){selectedId=id;renderList();renderDetail();};
 window.openPersonnelPanel=function(){
  var mask=document.getElementById('personnelPanelMask');if(!mask)return;
  currentFilter='all';document.querySelectorAll('[data-person-filter]').forEach(function(b){b.classList.toggle('active',b.getAttribute('data-person-filter')==='all');});
  renderList();renderDetail();mask.classList.add('show');
 };
 window.closePersonnelPanel=function(){var mask=document.getElementById('personnelPanelMask');if(mask)mask.classList.remove('show');};
 document.addEventListener('keydown',function(e){if(e.key==='Escape')window.closePersonnelPanel();});
})();
</script>

</body>
</html>
"""
# 演示视频托管在 GitHub 仓库中，通过 HTTPS 地址直接播放。
# 不再把 22MB 视频转成 Base64 塞进 HTML，避免 Streamlit Cloud 页面过大、
# 内存占用过高，以及部署环境中本地文件路径不一致导致“暂未添加视频”。
_VIDEO_URL = (
    "https://raw.githubusercontent.com/dai1yu/Classroom-Digital-Twin/"
    "main/%E6%93%8D%E4%BD%9C%E6%BC%94%E7%A4%BA.mp4"
)
html = html.replace("__VIDEO_DATA_URL__", _VIDEO_URL)
html = html.replace("__DT_LOGIN_ACCOUNTS__", json.dumps(LOGIN_ACCOUNTS, ensure_ascii=False))

components.html(html, height=960, scrolling=False)

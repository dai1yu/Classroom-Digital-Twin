# -*- coding: utf-8 -*-
"""
智能制造课堂数字孪生可视化大屏
参考用户提供的“智能工厂数字孪生平台.py”大屏布局与科技UI风格重构。
部署：GitHub 根目录放置 1.py 和 requirements.txt，Streamlit Cloud 启动文件设为 1.py。
仅依赖 streamlit；三维场景由浏览器端 Three.js CDN 渲染，不依赖 pygame / plotly / pandas。
"""
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="课堂教学数字孪生平台",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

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
.tool-actions{display:flex;gap:6px;margin-top:9px}
.tool-actions button{flex:1;min-width:0;padding:7px 5px;border-radius:2px;font-size:8px;cursor:pointer}
.tool-demo-btn{border:1px solid rgba(38,212,205,.48);background:rgba(0,131,145,.22);color:#bdfaff}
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
.tool-demo-statusbar{margin:12px 20px 0;padding:9px 12px;background:#0b2b3a;border:1px solid #1c5666;border-radius:6px;display:flex;align-items:center;gap:9px;font-size:11px}
.tool-demo-live{width:8px;height:8px;border-radius:50%;background:#42e1b2;box-shadow:0 0 12px #42e1b2}
.tool-demo-step{margin-left:auto;color:#68b6c3;font-size:9px;letter-spacing:1px}
.tool-demo-main{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(270px,.8fr);gap:12px;padding:12px 20px}
.tool-demo-visual,.tool-demo-side{min-width:0;border:1px solid #214c5b;border-radius:8px;background:linear-gradient(145deg,#0a1d2a,#071722);padding:12px}
.tool-visual-label,.tool-demo-label{font-size:10px;letter-spacing:1px;color:#83c2cd;margin-bottom:9px;font-weight:700}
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
@media(max-width:1100px){.tool-demo-controls{grid-template-columns:repeat(2,minmax(0,1fr))!important}}\n@media(max-width:900px){.tool-demo-mask{padding:4px!important}.tool-demo-window{width:99vw!important;height:98vh!important;max-height:98vh!important}.tool-demo-main{grid-template-columns:1fr!important;padding:8px 12px!important}.tool-machine-scene.tool3d-scene{height:48vh!important;min-height:320px!important}.tool-demo-controls{grid-template-columns:1fr!important;padding:9px 12px!important}.tool-demo-timeline{padding:0 12px 10px!important}.tool-demo-footer{padding:9px 12px!important}}
</style>
</head>
<body>
<div id="app">
<canvas id="scene"></canvas>
<div class="topbar">
  <div class="brand">课堂教学数字孪生平台<small>CLASSROOM DIGITAL TWIN · INTELLIGENT TRAINING CENTER</small></div>
  <div class="top-actions">
    <button class="top-btn" onclick="showPanel('overview')">实训总览</button>
    <button class="top-btn" onclick="showPanel('devices')">设备管理</button>
    <button class="top-btn" onclick="showPanel('data')">数据分析</button>
    <button class="top-btn" onclick="showPanel('camera')">视频监控</button>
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
  <div class="section-label">教学资源</div>
  <div class="video-demo-entry" onclick="openVideoDemo()">
    <div class="demo-left"><div class="demo-play">▶</div><div><b>视频操作演示</b><small>HPY-RS03 实训操作教学</small></div></div>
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
      <button class="tool-demo-btn" id="toolDemoBtn" onclick="startToolSetterDemo()">▶ 启动对刀演示</button>
      <button class="tool-beep-btn" id="toolBeepBtn" onclick="toggleToolBeep()">♫ 蜂鸣关闭</button>
    </div>
    <div class="tool-note">演示逻辑：绿＝安全接近；橙＝临近触发点；红＝接触对刀面并记录坐标。模拟信号，非真实机床测量。</div>
  </div>
</div>

<div class="actionbar">
  <button class="action" id="alarmBtn" onclick="toggleAlarm()">⚠ 设备告警</button>
  <button class="action" id="patrolBtn" onclick="runPatrol()">✓ 一键巡检</button>
  <button class="action" onclick="resetCameraView()">◎ 视角复位</button>
  <button class="action" onclick="dispatchTask()">⇧ 实训任务下发</button>
</div>
<div class="bottom">
 <div class="bottom-card"><label>当前实训任务</label><strong id="task">实训任务 #0826</strong><span class="spark">▰</span></div>
 <div class="bottom-card"><label>设备总数 / 在线设备</label><strong><span id="bottomDeviceTotal">07</span> / <span id="bottomOnlineCount">02</span></strong><small>台</small></div>
 <div class="bottom-card"><label>今日实训人数</label><strong id="bottomOutput">56</strong><small>人</small></div>
 <div class="bottom-card"><label>平均实训效率</label><strong>96.8</strong><small>%</small></div>
 <div class="bottom-card"><label>系统运行状态</label><strong id="systemState">待启动</strong><small id="systemStateHint">等待实训任务下发</small></div>
</div>


<div class="tool-demo-mask" id="toolDemoModal" onclick="closeToolDemo(event)">
  <section class="tool-demo-window" onclick="event.stopPropagation()">
    <header class="tool-demo-header">
      <div><div class="tool-demo-kicker">CNC TOOL SETTER · LIVE SIMULATION</div><h2>自动对刀过程监控</h2><p>HPY-RS03 数控实训台 · 自动对刀单元</p></div>
      <button class="tool-demo-close" onclick="closeToolDemo()">✕</button>
    </header>
    <div class="tool-demo-statusbar"><span class="tool-demo-live"></span><b id="demoStageTitle">准备就绪 · 等待启动</b><span class="tool-demo-step" id="demoStageStep">STAGE 01 / 04</span></div>
    <div class="tool-demo-main">
      <div class="tool-demo-visual">
        <div class="tool-visual-label">五轴结构化仿真视图 · 立式加工中心 / 自动对刀单元</div>
        <div class="tool-machine-scene tool3d-scene" id="toolMachineScene">
          <canvas id="tool3DCanvas" aria-label="可旋转的数控加工中心三维仿真"></canvas>
          <div class="tool3d-hud"><span><i class="hud-live"></i> CNC MACHINE · 3D LIVE</span><span id="demoMachineState">READY</span></div>
          <div class="tool3d-axis-readout"><div class="axis-readout-title">三轴实时位置 · MACHINE COORD</div><div class="axis-value axis-x"><i>X</i><span>左右 / 左右导轨</span><b id="demoReadoutX">0.000</b><em>mm</em></div><div class="axis-value axis-y"><i>Y</i><span>前后 / 纵向工作台</span><b id="demoReadoutY">0.000</b><em>mm</em></div><div class="axis-value axis-z"><i>Z</i><span>上下 / 主轴滑枕</span><b id="demoReadoutZ">8.000</b><em>mm</em></div><div class="axis-rpm">主轴转速 <b id="demoReadoutRPM">0</b> rpm</div></div>
          <div class="tool3d-axis-legend"><span><i class="axis-dot axis-x-dot"></i><b>X</b> 左右移动</span><span><i class="axis-dot axis-y-dot"></i><b>Y</b> 前后移动</span><span><i class="axis-dot axis-z-dot"></i><b>Z</b> 上下移动</span></div>
          <div class="tool3d-help">鼠标拖动旋转 · 滚轮缩放 · 右键平移</div>
          <div class="tool3d-crosshair">＋</div>
        </div>
        <div class="tool-distance-row"><span>当前安全距离</span><b id="demoDistance">8.00 mm</b></div>
        <div class="tool-distance-track"><i id="demoDistanceBar"></i></div>
        <div class="tool-demo-caption" id="demoStageMessage">刀尖位于安全接近区间，尚未接触对刀面。</div>
      </div>
      <div class="tool-demo-side">
        <div class="tool-demo-label">三色信号灯状态</div>
        <div class="tool-demo-lamps">
          <div class="demo-lamp green active" id="demoLampGreen"><i></i><span>绿灯</span><small>安全接近</small></div>
          <div class="demo-lamp amber" id="demoLampAmber"><i></i><span>橙灯</span><small>临近触发</small></div>
          <div class="demo-lamp red" id="demoLampRed"><i></i><span>红灯</span><small>触发记录</small></div>
        </div>
        <div class="tool-demo-label">实时坐标 / 触发数据</div>
        <div class="demo-coordinate-grid">
          <div><small>X 坐标</small><b id="demoCoordX">--.---</b><em>mm</em></div>
          <div><small>Y 坐标</small><b id="demoCoordY">--.---</b><em>mm</em></div>
          <div><small>Z 坐标</small><b id="demoCoordZ">等待触发</b><em>mm</em></div>
        </div>
        <div class="demo-offset-card"><small>刀长补偿计算</small><strong id="demoOffset">等待红灯触发</strong><span id="demoOffsetHint">触发后自动锁存坐标并计算</span></div>
      </div>
    </div>
    <div class="tool-demo-timeline">
      <div class="demo-stage active" id="demoStep1"><i>01</i><span>安全接近</span></div><div class="demo-stage" id="demoStep2"><i>02</i><span>临近提醒</span></div><div class="demo-stage" id="demoStep3"><i>03</i><span>触发采样</span></div><div class="demo-stage" id="demoStep4"><i>04</i><span>结果确认</span></div>
    </div>
    <div class="demo-manual tool-demo-controls">
      <div class="tool-control-group"><label>自动循环控制</label><button class="demo-jog primary" id="demoPauseBtn" onclick="pauseToolSetterDemo()">Ⅱ 暂停</button><button class="demo-jog" onclick="resetToolSetterDemo()">↺ 复位</button></div>
      <div class="tool-control-group axis-jog-group"><label>手动点动 X 轴 · 工作台左右</label><button class="demo-jog" onclick="jogToolAxis('x',-1)">X − 1.0</button><button class="demo-jog" onclick="jogToolAxis('x',-.1)">X − 0.1</button><button class="demo-jog" onclick="jogToolAxis('x',.1)">X + 0.1</button><button class="demo-jog" onclick="jogToolAxis('x',1)">X + 1.0</button></div>
<div class="tool-control-group axis-jog-group"><label>手动点动 Y 轴 · 工作台前后</label><button class="demo-jog" onclick="jogToolAxis('y',-1)">Y − 1.0</button><button class="demo-jog" onclick="jogToolAxis('y',-.1)">Y − 0.1</button><button class="demo-jog" onclick="jogToolAxis('y',.1)">Y + 0.1</button><button class="demo-jog" onclick="jogToolAxis('y',1)">Y + 1.0</button></div>
<div class="tool-control-group axis-jog-group"><label>手动点动 Z 轴 · 主轴上下</label><button class="demo-jog" onclick="jogToolAxis('z',-1)">Z − 1.0</button><button class="demo-jog" onclick="jogToolAxis('z',-.1)">Z − 0.1</button><button class="demo-jog" onclick="jogToolAxis('z',.1)">Z + 0.1</button><button class="demo-jog" onclick="jogToolAxis('z',1)">Z + 1.0</button></div>
      <div class="tool-control-group tool-feed-group"><label for="demoFeedRate">进给倍率 <b id="demoFeedValue">60%</b></label><input id="demoFeedRate" type="range" min="10" max="100" value="60" oninput="setDemoFeed(this.value)"><div class="tool-feed-scale"><span>慢速 10%</span><span>快速 100%</span></div></div>
    </div>
    <div class="tool-demo-footer"><div class="tool-demo-footnote" id="demoFooterNote">演示数据为模拟值，用于展示对刀流程。</div><button class="tool-demo-restart" id="demoRestartBtn" onclick="startToolSetterDemo()">▶ 开始演示</button></div>
    <div class="tool-demo-report" id="demoReport" hidden><b>✓ 对刀检测完成</b><span>触发信号已记录 · 坐标已锁存 · 刀长补偿已生成</span></div>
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
renderer.setPixelRatio(Math.min(devicePixelRatio,1.8));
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
const key=new THREE.DirectionalLight(0xf1fbff,3.25);key.position.set(-12,24,15);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-24;key.shadow.camera.right=24;key.shadow.camera.top=24;key.shadow.camera.bottom=-24;scene.add(key);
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
let last=0;
function animate(t){
 requestAnimationFrame(animate);
 const sec=t*.001;
 stations.forEach((lamp,i)=>{if(lamp.material && lamp.material.emissive) lamp.material.emissiveIntensity=.55+.25*Math.sin(sec*2+i*.4);});
 if(patrol){people[0].position.x=-10+Math.sin(sec*.55)*2.3;people[0].position.z=-1.2+Math.cos(sec*.55)*1.0;}
 controls.update();renderer.render(scene,camera);
}
requestAnimationFrame(animate);
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);});
</script>

<script type="module">
import * as T from 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';
import {OrbitControls} from 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js';
let tool3d=null;
function initToolSetter3D(){
 const canvas=document.getElementById('tool3DCanvas'); if(!canvas||tool3d)return;
 const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.7));renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.outputColorSpace=T.SRGBColorSpace;
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.28;
 const scene=new T.Scene();scene.background=new T.Color(0x111d26);scene.fog=new T.Fog(0x111d26,18,34);
 const camera=new T.PerspectiveCamera(32,canvas.clientWidth/canvas.clientHeight,.1,100);camera.position.set(10.8,6.7,11.2);
 const controls=new OrbitControls(camera,canvas);controls.enableDamping=true;controls.dampingFactor=.055;controls.target.set(0,2.65,-.10);controls.minDistance=7;controls.maxDistance=19;controls.maxPolarAngle=Math.PI*.49;
 scene.add(new T.HemisphereLight(0xe4f5ff,0x26313a,2.35));
 const key=new T.DirectionalLight(0xfff3df,3.6);key.position.set(-7,12,9);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-12;key.shadow.camera.right=12;key.shadow.camera.top=12;key.shadow.camera.bottom=-12;key.shadow.bias=-.00025;scene.add(key);
 const fill=new T.DirectionalLight(0x78c9e8,1.7);fill.position.set(8,7,-6);scene.add(fill);
 const inner=new T.PointLight(0xd9f5ff,22,12);inner.position.set(0,4.2,2.3);scene.add(inner);
 const mat=(color,metalness=.3,roughness=.4,extra={})=>new T.MeshStandardMaterial({color,metalness,roughness,...extra});
 const shell=mat(0xcbd3d5,.36,.3),shellLight=mat(0xe4e8e8,.28,.32),shellDark=mat(0x25333d,.68,.31),graphite=mat(0x111c24,.72,.27),steel=mat(0x89999f,.86,.23),steelBright=mat(0xc5d0d1,.9,.19),rail=mat(0x465963,.82,.27),rubber=mat(0x17232a,.12,.72),glass=new T.MeshPhysicalMaterial({color:0x183746,metalness:.25,roughness:.12,transparent:true,opacity:.42,clearcoat:1}),cyan=mat(0x20cce0,.35,.22,{emissive:0x087b94,emissiveIntensity:.28}),amber=mat(0xe8aa36,.22,.35);
 function box(p,x,y,z,w,h,d,m,bevel=false){const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;p.add(o);return o;}
 function cyl(p,x,y,z,r1,r2,h,m,n=32){const o=new T.Mesh(new T.CylinderGeometry(r1,r2,h,n),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;p.add(o);return o;}
 function rod(p,a,b,r,m){const A=new T.Vector3(...a),B=new T.Vector3(...b),v=B.clone().sub(A);const o=new T.Mesh(new T.CylinderGeometry(r,r,v.length(),16),m);o.position.copy(A.add(B).multiplyScalar(.5));o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());o.castShadow=true;p.add(o);return o;}
 function line(p,a,b,r,m){const g=new T.BufferGeometry().setFromPoints([new T.Vector3(...a),new T.Vector3(...b)]);const o=new T.Line(g,new T.LineBasicMaterial({color:m,transparent:true,opacity:.7}));p.add(o);return o;}
 // Workshop floor and subtle industrial grid
 const floor=box(scene,0,-.2,0,18,.35,14,mat(0x4a555b,.18,.76));floor.receiveShadow=true;
 const grid=new T.GridHelper(18,36,0x397080,0x294653);grid.position.y=-.015;grid.material.transparent=true;grid.material.opacity=.28;scene.add(grid);
 // Machine foundation: cast-iron plinth, feet and chamfer-like stacked skirts
 box(scene,0,.25,0,8.5,.62,5.15,graphite);
 box(scene,0,.62,0,8.15,.24,4.85,rail);
 box(scene,0,.79,0,7.85,.18,4.62,steel);
 box(scene,0,.91,0,7.55,.12,4.42,shellDark);
 for(const x of [-3.55,3.55])for(const z of [-1.95,1.95]){cyl(scene,x,.02,z,.22,.24,.34,graphite);cyl(scene,x,.19,z,.16,.18,.08,steel);}
 // Heavy rear casting and left electrical cabinet
 box(scene,0,3.15,-1.78,7.6,4.75,.62,shellDark);
 box(scene,-2.65,3.1,-1.35,2.25,4.35,1.55,shell);
 box(scene,-2.65,3.1,-.54,2.05,3.35,.08,graphite);
 box(scene,-2.65,3.1,-.48,1.83,3.02,.035,glass);
 // Left cabinet ventilation louvers and service hatch
 box(scene,-2.65,2.95,-.425,1.32,1.85,.035,mat(0x34434b,.55,.45));
 for(let i=0;i<8;i++)for(let j=0;j<6;j++)box(scene,-3.20+i*.16,2.28+j*.20,-.39,.105,.105,.025,steel);
 box(scene,-3.46,4.45,-.38,.16,.55,.08,steel);cyl(scene,-3.36,4.4,-.29,.045,.045,.09,graphite,16);
 // Upper bridge and right support: robust gantry frame
 box(scene,0,5.48,-1.32,6.75,.58,1.45,shell);
 box(scene,3.15,3.22,-.75,.66,4.45,2.35,shell);
 box(scene,3.15,3.25,.47,.5,3.55,.10,shellLight);
 box(scene,3.15,3.25,.535,.35,3.18,.035,glass);
 // Front door rails, thick lower sill and polished edges
 box(scene,-.15,1.27,2.05,7.0,.48,.42,shell);
 box(scene,-.15,5.03,1.85,7.0,.18,.22,shellLight);
 for(const x of [-3.42,3.12]){box(scene,x,3.15,1.98,.22,3.65,.25,shellLight);box(scene,x,3.15,2.12,.055,3.3,.035,steel);}
 // Sliding door glazing panels, leave center opening clear like a real accessible machine
 box(scene,-1.78,3.22,2.00,2.75,3.42,.10,glass);
 box(scene,1.78,3.22,2.00,2.35,3.42,.10,glass);
 for(const x of [-3.08,-.42,.58,2.96]){box(scene,x,3.2,2.08,.045,3.15,.045,steel);}
 box(scene,-3.02,3.12,2.18,.10,1.08,.12,graphite);box(scene,-3.02,3.12,2.26,.035,.8,.04,steel);
 // Interior back wall ribs and bright machine work lights
 for(let x=-2.4;x<=2.4;x+=.8)box(scene,x,3.3,-1.36,.045,3.8,.06,steel);
 for(const x of [-2.5,2.5]){box(scene,x,4.75,.85,.09,.12,1.65,mat(0xe7f5f5,.05,.2,{emissive:0xa7dce5,emissiveIntensity:.45}));const l=new T.PointLight(0xd7f4ff,5,5);l.position.set(x,4.4,.5);scene.add(l);}
 // 真实三轴叠层运动机构：Y轴底层滑台沿机床前后(Z世界轴)移动，X轴工作台在其上左右移动
 // 固定Y向精密导轨（机床前后方向），安装在底座上
 for(const x of [-2.35,2.35]){
  box(scene,x,1.04,0,.22,.16,3.55,steel);
  box(scene,x,1.13,0,.105,.055,3.28,steelBright);
  for(let z=-1.48;z<=1.48;z+=.34)cyl(scene,x,1.17,z,.035,.035,.045,graphite,12);
 }
 // Y向滚珠丝杆与后端伺服驱动
 rod(scene,[0,.98,-1.58],[0,.98,1.58],.055,steelBright);
 cyl(scene,0,.98,-1.72,.16,.16,.24,graphite,24);
 // Y轴鞍座：整块底层滑台连同X轴机构前后移动
 const ySaddle=new T.Group();ySaddle.position.set(0,0,.15);scene.add(ySaddle);
 box(ySaddle,0,1.12,0,5.35,.18,3.28,graphite);
 for(const x of [-2.35,2.35]){
  box(ySaddle,x,1.27,0,.48,.16,.72,steel);
  box(ySaddle,x,1.36,0,.24,.08,.48,steelBright);
 }
 // X向导轨与滚珠丝杆安装在Y轴鞍座上，随Y轴一起前后运动
 for(const z of [-1.18,1.18]){
  box(ySaddle,0,1.25,z,5.45,.12,.20,steel);
  box(ySaddle,0,1.33,z,5.15,.045,.095,steelBright);
  for(let x=-2.45;x<=2.45;x+=.38)cyl(ySaddle,x,1.37,z,.032,.032,.045,graphite,12);
 }
 rod(ySaddle,[-2.62,1.18,0],[2.62,1.18,0],.045,steelBright);
 // X轴工作台滑座：工作台、夹具和工件全部随X轴左右移动
 const carriage=new T.Group();carriage.position.set(.35,0,0);ySaddle.add(carriage);
 box(carriage,0,1.30,0,3.7,.32,2.55,steel);
 // T slots, rails and clamps
 for(let z=-1.05;z<=1.05;z+=.35){box(carriage,0,1.475,z,3.45,.025,.045,graphite);box(carriage,0,1.49,z,3.10,.012,.012,steelBright);}
 // 三轴立式加工中心：不设置旋转工作台，采用标准X/Y直线移动工作台
 // Y轴鞍座上布置两条精密直线导轨、滑块与中央滚珠丝杆
 for(const x of [-1.92,1.92]){
  box(ySaddle,x,1.43,0,.16,.12,2.72,steelBright);
  for(const z of [-1.05,-.35,.35,1.05])box(ySaddle,x,1.52,z,.34,.12,.42,graphite);
 }
 rod(ySaddle,[0,1.42,-1.28],[0,1.42,1.28],.055,steelBright);
 // X轴工作台：厚重铸铁台面、两侧支撑滑块和清晰可见的T型槽
 box(carriage,0,1.58,0,3.82,.28,2.42,steel);
 box(carriage,0,1.735,0,3.66,.055,2.28,steelBright);
 for(let z=-.98;z<=.99;z+=.39){
  box(carriage,0,1.77,z,3.45,.026,.075,graphite);
  box(carriage,0,1.785,z,3.22,.012,.018,steelBright);
 }
 for(const x of [-1.72,1.72])for(const z of [-.86,.86]){
  box(carriage,x,1.49,z,.34,.14,.42,graphite);
  box(carriage,x,1.57,z,.22,.055,.30,steelBright);
 }
 // X轴丝杆端部轴承座与联轴器
 box(carriage,-1.94,1.40,0,.16,.22,.34,graphite);
 box(carriage,1.94,1.40,0,.16,.22,.34,graphite);
 // 标准机用平口虎钳：固定钳口、活动钳口、导轨和丝杆
 box(carriage,0,1.94,-.04,2.10,.22,.92,graphite);
 box(carriage,-.70,2.12,-.04,.20,.34,1.00,steel);
 box(carriage,.70,2.12,-.04,.20,.34,1.00,steel);
 box(carriage,0,2.30,-.04,1.25,.12,.72,steelBright);
 box(carriage,0,2.42,-.04,.92,.18,.48,steel);
 // 工件：带台阶与钻孔的铝合金加工件，直接夹持在虎钳上
 box(carriage,0,2.56,-.04,1.12,.22,.58,steelBright);
 for(const x of [-.34,0,.34]){
  cyl(carriage,x,2.68,-.04,.085,.085,.025,graphite,24);
  cyl(carriage,x,2.695,-.04,.048,.048,.014,steel,24);
 }
 // 钳口压板、紧固螺栓与底部定位键
 for(const x of [-.88,.88]){
  cyl(carriage,x,2.05,-.04,.085,.085,.10,steelBright,20);
  box(carriage,x,2.12,-.04,.22,.06,.14,graphite);
 }
 // Z轴立柱与主轴箱：立柱固定，主轴箱沿垂直精密导轨上下运动
 // 后部厚重立柱采用箱形铸件结构，形成参考图中的门式支撑轮廓
 box(scene,1.62,3.38,-1.55,2.05,4.95,.88,shellDark);
 box(scene,1.62,3.40,-1.04,1.72,4.52,.16,shell);
 // 立柱正面的两条Z轴淬硬导轨与滚柱滑块
 for(const x of [.92,2.32]){
  box(scene,x,3.45,-.925,.13,4.30,.10,steelBright);
  box(scene,x,3.45,-.84,.07,4.08,.045,rail);
  for(let y=1.62;y<=5.30;y+=.52)box(scene,x, y,-.77,.24,.30,.16,graphite);
 }
 // Z轴滚珠丝杆与上端伺服电机
 rod(scene,[1.62,1.58,-.72],[1.62,5.52,-.72],.065,steelBright);
 cyl(scene,1.62,5.60,-.72,.20,.20,.28,graphite,24);
 // 主轴箱作为独立Z轴滑动部件，连同主轴、刀柄、刀具整体上下移动
 const zAxis=new T.Group();zAxis.position.set(1.62,.48,.95);scene.add(zAxis);
 box(zAxis,0,4.65,-1.08,1.85,1.55,1.55,shellDark);
 box(zAxis,0,4.65,-.25,1.58,1.28,.16,steel);
 box(zAxis,0,4.65,-.15,1.34,1.05,.08,blueMat());
 for(const x of [-.69,.69])box(zAxis,x,4.65,-.08,.075,1.1,.08,graphite);
 // Spindle nose with multiple precision rings
 cyl(zAxis,0,3.72,.05,.48,.54,.72,steel);cyl(zAxis,0,3.31,.05,.38,.43,.16,graphite);
 cyl(zAxis,0,3.15,.05,.29,.34,.18,steelBright);cyl(zAxis,0,2.99,.05,.20,.25,.18,graphite);
 cyl(zAxis,0,2.83,.05,.14,.19,.16,steel);cyl(zAxis,0,2.68,.05,.095,.13,.16,graphite);
 const toolBody=cyl(zAxis,0,2.39,.05,.07,.10,.48,steelBright,24);
 cyl(zAxis,0,2.62,.05,.12,.12,.07,graphite,24);
 const toolTip=new T.Mesh(new T.ConeGeometry(.055,.16,24),steelBright);toolTip.position.set(0,2.07,.05);toolTip.rotation.z=Math.PI;zAxis.add(toolTip);
 // Spindle cooling hoses and cable carrier
 const hosePts=[new T.Vector3(.78,5.2,-1.35),new T.Vector3(1.0,4.95,-1.0),new T.Vector3(1.02,4.15,-.55),new T.Vector3(.78,3.8,-.15)];
 zAxis.add(new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(hosePts),48,.065,12,false),mat(0x151f26,.35,.36)));
 for(let i=0;i<8;i++)box(zAxis,-.82,4.1+i*.14,-1.05,.055,.06,1.12,steel);
 // Coolant nozzles and translucent blue coolant stream
 rod(scene,[2.25,4.55,.55],[.65,3.35,.25],.055,steel);rod(scene,[2.12,4.5,.6],[.72,3.22,.3],.027,cyan);
 const coolantCurve=new T.CatmullRomCurve3([new T.Vector3(2.08,4.45,.58),new T.Vector3(1.55,4.12,.5),new T.Vector3(.95,3.5,.32),new T.Vector3(.20,2.85,.1)]);
 const coolant=new T.Mesh(new T.TubeGeometry(coolantCurve,48,.018,8,false),new T.MeshBasicMaterial({color:0x2ddcf2,transparent:true,opacity:.85}));scene.add(coolant);
 // 自动对刀仪安装在工作台右前侧独立基座上，检测时刀尖沿Z轴下降触发
 const setter=new T.Group();setter.position.set(1.48,1.86,.78);carriage.add(setter);
 cyl(setter,0,.10,0,.43,.43,.20,graphite);cyl(setter,0,.24,0,.34,.34,.09,steel);cyl(setter,0,.34,0,.27,.27,.09,steelBright);
 cyl(setter,0,.44,0,.22,.22,.10,graphite);cyl(setter,0,.52,0,.28,.28,.07,amber);
 const sensorTop=cyl(setter,0,.59,0,.24,.24,.07,steelBright);
 const sensorRing=new T.Mesh(new T.TorusGeometry(.22,.022,12,48),mat(0x35dce8,.45,.2,{emissive:0x0a8391,emissiveIntensity:.2}));sensorRing.rotation.x=Math.PI/2;sensorRing.position.y=.64;setter.add(sensorRing);
 // Realistic CNC exterior details: upper roof, side service doors and control pendant
 box(scene,0,5.86,-1.48,7.72,.22,3.65,shellLight);
 box(scene,3.82,2.95,-.35,.20,3.55,2.65,shellDark);
 box(scene,3.94,2.92,-.28,.08,2.65,2.05,shell);
 for(let y=1.85;y<=4.05;y+=.22)box(scene,4.0,y,-.28,.035,.045,1.7,steel);
 // Operator control pendant mounted on the right front corner
 const pendant=new T.Group();pendant.position.set(4.05,3.55,1.12);pendant.rotation.y=-.18;scene.add(pendant);
 box(pendant,0,0,0,.72,1.18,.22,graphite);
 box(pendant,0,.28,.125,.56,.42,.035,mat(0x102c39,.5,.18));
 box(pendant,0,.28,.148,.49,.34,.018,mat(0x1b7182,.3,.22,{emissive:0x0a4251,emissiveIntensity:.65}));
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)cyl(pendant,-.19+j*.19,-.18-i*.14,.15,.035,.035,.035,[amber,steelBright,cyan][(i+j)%3],16);
 cyl(pendant,.22,-.48,.15,.065,.065,.045,amber,20);
 // Front apron, sliding-door bottom rail and safety-window frame
 box(scene,0,1.62,2.22,6.85,.16,.16,steel);
 box(scene,0,4.94,2.18,6.82,.12,.12,steel);
 for(const x of [-3.28,3.28])for(const y of [1.55,4.78])cyl(scene,x,y,2.30,.055,.055,.035,graphite,16);
 // Work light reflections and fine guideway hardware
 for(const z of [-1.24,1.24])for(let x=-2.95;x<=2.95;x+=.58)cyl(scene,x,1.22,z,.045,.045,.045,steelBright,16);
 // Coolant return tray and chip conveyor lip
 box(scene,0,.98,-1.72,6.55,.10,.32,graphite);
 box(scene,0,1.03,-1.91,6.2,.08,.10,steel);
 // High-detail vertical machining centre enclosure: solid side castings and open safety doors
 // Outer side cheeks with stepped shoulders and dark lower casting
 box(scene,-3.92,3.05,-.55,.30,3.85,3.55,shellLight);
 box(scene,3.92,3.05,-.55,.30,3.85,3.55,shellLight);
 box(scene,-3.78,1.28,.82,.48,.30,2.15,shellDark);
 box(scene,3.78,1.28,.82,.48,.30,2.15,shellDark);
 // Heavy front sliding-door frames; glass panels sit partially open to reveal machining
 box(scene,-2.18,3.18,2.34,.10,3.36,.16,steelBright);
 box(scene,-.78,3.18,2.34,.10,3.36,.16,steelBright);
 box(scene,-1.48,4.82,2.34,1.48,.10,.16,steelBright);
 box(scene,-1.48,1.53,2.34,1.48,.10,.16,steelBright);
 box(scene,1.72,3.18,2.34,.10,3.36,.16,steelBright);
 box(scene,2.92,3.18,2.34,.10,3.36,.16,steelBright);
 box(scene,2.32,4.82,2.34,1.30,.10,.16,steelBright);
 box(scene,2.32,1.53,2.34,1.30,.10,.16,steelBright);
 // Door handles, recessed pulls, safety interlock and rubber seals
 for(const x of [-2.02,-.94,1.88,2.76]){
   box(scene,x,3.2,2.47,.065,.72,.07,graphite);
   box(scene,x,3.2,2.515,.025,.54,.025,steelBright);
 }
 for(const x of [-3.1,3.1])for(const y of [1.72,4.58])cyl(scene,x,y,2.39,.055,.055,.045,graphite,20);
 // Y轴伸缩式防护风琴罩：随鞍座前后伸缩的分节钢板护罩
 for(const x of [-2.18,2.18]){
  for(let i=0;i<10;i++){
   const zz=-1.45+i*.27;
   box(scene,x,1.20,zz,.32,.30,.045,graphite);
   box(scene,x,1.36,zz,.32,.025,.025,steel);
  }
 }
 // 主轴立柱侧面的电缆拖链，连接固定立柱与移动主轴箱
 const chainPts=[new T.Vector3(2.62,5.25,-.65),new T.Vector3(2.88,4.9,-.2),new T.Vector3(2.88,3.5,.05),new T.Vector3(2.62,2.9,.25)];
 const cable=new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(chainPts),40,.075,10,false),graphite);scene.add(cable);
 for(let i=0;i<16;i++)box(scene,2.88,4.85-i*.12,-.18,.18,.055,.18,steel);
 // Precision vice on the machine table with fixed/moving jaws and T-slot clamps
 box(carriage,0,1.78,.10,2.18,.24,1.05,graphite);
 box(carriage,-.72,1.98,.10,.22,.32,1.12,steel);
 box(carriage,.72,1.98,.10,.22,.32,1.12,steel);
 box(carriage,0,2.13,.10,1.35,.10,.78,steelBright);
 for(const x of [-.88,.88]){cyl(carriage,x,1.91,.10,.10,.10,.12,steelBright,24);cyl(carriage,x,2.08,.10,.055,.055,.08,graphite,20);}
 // 真实加工件细节：工件直接安装在X轴虎钳中，不存在A/B旋转轴
 for(const x of [-.43,.43]){
  cyl(carriage,x,2.68,-.04,.075,.075,.025,graphite,24);
  cyl(carriage,x,2.695,-.04,.045,.045,.014,steel,24);
 }
 // 虎钳底座定位螺栓与压板细节
 for(const x of [-.92,.92])for(const z of [-.30,.30]){
  cyl(carriage,x,1.77,z,.045,.045,.035,graphite,16);
 }
 // 对刀仪周边防护底座与校准块，随工作台X/Y定位移动
 box(carriage,1.48,1.72,.78,.74,.12,.66,graphite);
 box(carriage,1.48,1.80,.78,.58,.06,.50,steel);
 // Fine scale strips, fasteners and recessed access panels on both enclosure cheeks
 for(const side of [-1,1]){
   const sx=side*4.09;
   box(scene,sx,3.08,-.48,.025,1.95,1.55,graphite);
   for(let i=0;i<8;i++)box(scene,sx+side*.018,2.25+i*.22,-.48,.025,.035,1.28,steel);
   for(let y of [1.55,4.55])for(let z of [-1.75,1.55])cyl(scene,side*4.10,y,z,.045,.045,.035,steelBright,16);
 }
 // Real workshop environment beyond the machine enclosure
 box(scene,0,4.0,-7.0,18,.18,.18,steel);
 box(scene,0,2.25,-7.08,18,3.35,.16,mat(0x66757b,.22,.72));
 for(let x=-7.5;x<=7.5;x+=2.5){
   box(scene,x,4.05,-6.96,.075,3.65,.12,steel);
   box(scene,x,2.55,-6.96,2.25,1.65,.035,glass);
 }
 for(let x=-6;x<=6;x+=4){
   box(scene,x,5.35,-5.8,2.0,.08,.55,mat(0xe8f0ec,.08,.24,{emissive:0xc4e5ec,emissiveIntensity:.55}));
   const wl=new T.PointLight(0xd9f3ff,2.2,7);wl.position.set(x,5.0,-4.6);scene.add(wl);
 }
 // Rear tool cabinets and steel workbench, visible through the machine opening
 box(scene,-5.8,1.1,-5.5,2.25,.16,.85,rail);
 box(scene,-5.8,1.75,-5.82,1.9,1.12,.12,shellDark);
 for(let i=0;i<6;i++)box(scene,-6.55+i*.30,1.9,-5.72,.18,.32,.06,steel);
 box(scene,5.55,1.08,-5.45,2.4,.14,.92,rail);
 box(scene,5.55,1.65,-5.75,2.05,1.0,.12,shell);
 for(let i=0;i<5;i++)cyl(scene,4.82+i*.34,2.25,-5.65,.075,.075,.35,amber,18);
 // Machine status beacon mounted on the roof
 cyl(scene,3.12,6.05,-1.25,.12,.12,.12,graphite,24);
 cyl(scene,3.12,6.19,-1.25,.095,.095,.16,amber,24);
 const beaconGlow=new T.PointLight(0x37d9bd,1.4,2.5);beaconGlow.position.set(3.12,6.35,-1.25);scene.add(beaconGlow);
 // Small bolts, seams, service panels, warning decals, feet and chips
 for(const x of [-3.35,-2.0,2.0,3.35])for(const z of [-1.7,1.7])cyl(scene,x,1.03,z,.045,.045,.035,steelBright,12);
 for(let i=0;i<14;i++){const chip=box(scene,Math.sin(i*2.4)*2.2,1.03,Math.cos(i*1.7)*1.4,.045,.018,.12,steel);chip.rotation.y=i*.73;}
 box(scene,-3.8,1.35,2.18,.32,.24,.04,amber);
 // XYZ运动轨迹严格对应机床机械结构：X蓝色左右、Y橙色前后、Z红色上下
 const axisLabels=new T.Group();scene.add(axisLabels);
 const axisSpecs=[
  {name:'X',desc:'左右 · 工作台',origin:new T.Vector3(-2.65,1.92,2.12),dir:new T.Vector3(1,0,0),length:2.25,color:0x58aaff},
  {name:'Y',desc:'前后 · 鞍座',origin:new T.Vector3(-3.18,1.48,-1.18),dir:new T.Vector3(0,0,1),length:2.65,color:0xffad45},
  {name:'Z',desc:'上下 · 主轴箱',origin:new T.Vector3(3.55,2.12,.12),dir:new T.Vector3(0,1,0),length:2.85,color:0xff5656}
 ];
 axisSpecs.forEach(spec=>{
  const arrow=new T.ArrowHelper(spec.dir,spec.origin,spec.length,spec.color,.34,.19);axisLabels.add(arrow);
  const cv=document.createElement('canvas');cv.width=320;cv.height=96;const cx=cv.getContext('2d');
  cx.fillStyle='#071923';cx.fillRect(0,0,320,96);cx.strokeStyle='#ffffff66';cx.lineWidth=3;cx.strokeRect(2,2,316,92);
  cx.fillStyle='#'+spec.color.toString(16).padStart(6,'0');cx.font='bold 52px Arial';cx.fillText(spec.name,16,64);
  cx.fillStyle='#e7f7fa';cx.font='bold 24px Arial';cx.fillText(spec.desc,104,59);
  const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;
  const sprite=new T.Sprite(new T.SpriteMaterial({map:tex,transparent:true,depthTest:false}));
  sprite.position.copy(spec.origin).add(spec.dir.clone().multiplyScalar(spec.length+.35));sprite.scale.set(.95,.29,1);axisLabels.add(sprite);
 });
 // 三轴轨迹线与导轨平行，直接对应各自的机械运动方向
 const axisLine=(a,b,color)=>{const g=new T.BufferGeometry().setFromPoints([new T.Vector3(...a),new T.Vector3(...b)]);const m=new T.LineBasicMaterial({color,transparent:true,opacity:.92});const l=new T.Line(g,m);axisLabels.add(l);};
 axisLine([-2.65,1.91,2.12],[2.15,1.91,2.12],0x58aaff);
 axisLine([-3.18,1.47,-1.18],[-3.18,1.47,1.75],0xffad45);
 axisLine([3.55,2.12,.12],[3.55,5.15,.12],0xff5656);
 let zTarget=.48,zCurrent=.48,xTarget=.35,xCurrent=.35,yTarget=.15,yCurrent=.15,phase='idle',rpm=0,spin=0;
 const resize=()=>{const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();};
 const ro=new ResizeObserver(resize);ro.observe(canvas);
 function animate(){requestAnimationFrame(animate);controls.update();xCurrent+=(xTarget-xCurrent)*.12;yCurrent+=(yTarget-yCurrent)*.12;carriage.position.x=xCurrent;ySaddle.position.z=yCurrent;zCurrent+=(zTarget-zCurrent)*.10;zAxis.position.y=zCurrent;spin+=rpm?rpm*.0007:0;toolBody.rotation.y=spin;
  const hit=phase==='contact';sensorRing.material.emissiveIntensity=hit?1.5:.2;sensorRing.material.emissive.setHex(hit?0x23dce8:0x0a8391);
  coolant.material.opacity=phase==='approach'||phase==='near'?.72:.16;renderer.render(scene,camera);}
 animate();
 tool3d={renderer,scene,camera,controls,zAxis,setter,sensorRing,carriage,ySaddle,axisLabels,setAxes(x,y){xTarget=.35+(x+12.438)*.025;yTarget=.15+(y-3.216)*.025;},setZ(v){zTarget=.13+Math.max(0,Math.min(8,v))*.04375;},setPhase(v){phase=v;},setRPM(v){rpm=v;},resize};
}
function blueMat(){return new T.MeshStandardMaterial({color:0x314b5b,metalness:.58,roughness:.31});}
window.initToolSetter3D=()=>{try{initToolSetter3D();}catch(e){console.error('tool 3D init failed',e);const s=document.getElementById('demoMachineState');if(s)s.textContent='3D LOAD ERROR';}};
window.updateToolSetter3D=(x,y,z,phase,rpm)=>{if(tool3d){tool3d.setAxes(x,y);tool3d.setZ(z);tool3d.setPhase(phase);tool3d.setRPM(rpm);}};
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
  if(title)title.textContent=state==='green'?'安全接近区间':state==='amber'?'临近对刀点':'对刀触发 · 坐标已记录';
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
function closeToolDemo(e){
  if(e && e.target.id!=='toolDemoModal')return;
  document.getElementById('toolDemoModal').classList.remove('show');
  if(toolDemoRunning)pauseToolSetterDemo();
}
let demoManualX=-12.438,demoManualY=3.216,demoManualZ=8.0,demoFeed=60;
function jogToolAxis(axis,delta){
 if(toolDemoRunning){toast('自动对刀运行中，请先复位后再手动点动');return;}
 const limits={x:[-80,80],y:[-60,60],z:[-2,30]};
 if(axis==='x')demoManualX=Math.max(limits.x[0],Math.min(limits.x[1],demoManualX+delta));
 else if(axis==='y')demoManualY=Math.max(limits.y[0],Math.min(limits.y[1],demoManualY+delta));
 else demoManualZ=Math.max(limits.z[0],Math.min(limits.z[1],demoManualZ+delta));
 const put=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
 put('demoReadoutX',demoManualX.toFixed(3));put('demoReadoutY',demoManualY.toFixed(3));put('demoReadoutZ',demoManualZ.toFixed(3));
 if(axis==='x')put('demoCoordX',demoManualX.toFixed(3));if(axis==='y')put('demoCoordY',demoManualY.toFixed(3));
 if(axis==='z'){put('demoCoordZ',demoManualZ.toFixed(3));put('demoDistance',Math.max(0,demoManualZ).toFixed(2)+' mm');}
 if(window.updateToolSetter3D)window.updateToolSetter3D(demoManualX,demoManualY,demoManualZ,'approach',0);
 put('demoMachineState','JOG / '+axis.toUpperCase()+' AXIS');
 toast(axis.toUpperCase()+' 轴手动点动：'+(axis==='x'?demoManualX:axis==='y'?demoManualY:demoManualZ).toFixed(3)+' mm');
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
  if(rz)rz.textContent=(stage===1?'8.000':stage===2?'0.800':stage===3?'-86.520':'SAFE');
  const rpm=document.getElementById('demoReadoutRPM');
  if(rpm)rpm.textContent=(stage===1?'1200':stage===2?'450':stage===3?'0':'0');
}
let toolDemoElapsed=0,toolDemoLastTick=0,toolDemoPaused=false,toolDemoLoop=null;
function updateToolDemoReadout(stage,x,y,z,dist,rpm){
 const put=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v;};
 demoManualX=x;demoManualY=y;demoManualZ=z;
 put('demoReadoutX',x.toFixed(3));put('demoReadoutY',y.toFixed(3));put('demoReadoutZ',z.toFixed(3));
 put('demoDistance',Math.max(0,dist).toFixed(2)+' mm');put('demoReadoutRPM',String(rpm));
 if(window.updateToolSetter3D)window.updateToolSetter3D(x,y,z,stage>=3?'contact':stage===2?'near':'approach',rpm);
}
function setDemoStage(stage,title,message,distance,step){
 const titleEl=document.getElementById('demoStageTitle');if(titleEl)titleEl.textContent=title;
 const stepEl=document.getElementById('demoStageStep');if(stepEl)stepEl.textContent='STAGE '+String(stage).padStart(2,'0')+' / 04';
 const msg=document.getElementById('demoStageMessage');if(msg)msg.textContent=message;
 const dist=document.getElementById('demoDistance');if(dist)dist.textContent=distance;
 const bar=document.getElementById('demoDistanceBar');if(bar)bar.style.width=(stage===1?'100%':stage===2?'48%':stage===3?'0%':'0%');
 ['demoStep1','demoStep2','demoStep3','demoStep4'].forEach((id,i)=>{const e=document.getElementById(id);if(e)e.classList.toggle('active',i+1===stage);});
 const footer=document.getElementById('demoFooterNote');if(footer)footer.textContent=step;
 const machine=document.getElementById('demoMachineState');if(machine)machine.textContent=stage===3?'PROBE TRIGGERED':stage===4?'CYCLE COMPLETE':'AUTO RUN';
}
function finishToolSetterDemo(){
 toolDemoRunning=false;toolDemoPaused=false;if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 const btn=document.getElementById('toolDemoBtn');if(btn){btn.disabled=false;btn.textContent='↻ 再次演示对刀';}
 const restart=document.getElementById('demoRestartBtn');if(restart){restart.disabled=false;restart.textContent='↻ 重新演示';}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=false;
}
function runToolDemoFrame(){
 if(!toolDemoRunning||toolDemoPaused)return;
 const now=performance.now(),dt=Math.min(.08,(now-toolDemoLastTick)/1000||0);toolDemoLastTick=now;
 toolDemoElapsed+=dt*(demoFeed/60);
 const t=toolDemoElapsed;
 let stage=1,z=8,dist=8,rpm=1200,x=-32.438,y=15.216;
 if(t<2.4){const p=Math.max(0,Math.min(1,t/2.4));x=-32.438+20*p;y=15.216-12*p;}else{x=-12.438;y=3.216;}
 if(t>=2.4&&t<5.0){const p=(t-2.4)/2.6;z=8-p*7.2;dist=z;}
 if(t>=5.0&&t<6.2){stage=2;const p=(t-5.0)/1.2;z=.8-p*.8;dist=Math.max(0,z);rpm=450;}
 if(t>=6.2&&t<7.4){stage=3;z=-.12;dist=0;rpm=0;}
 if(t>=7.4){stage=4;z=8;dist=8;rpm=0;}
 updateToolDemoReadout(stage,x,y,z,dist,rpm);
 const stageText=[
  ['XY 轴定位 · 安全接近','X 轴工作台左右移动、Y 轴工作台前后移动，先将对刀仪移动到主轴刀尖正下方，再进入 Z 轴接近流程。','绿灯：X/Y 定位完成，刀尖保持安全高度。'],
  ['Z 轴临近对刀点 · 橙灯提醒','X/Y 轴保持定位，Z 轴主轴滑枕向下进给，进入低速触发窗口。','橙灯：Z 轴进入临近触发区，进给减速。'],
  ['对刀触发 · 红灯亮起','刀尖接触对刀仪测量面，触发信号锁存当前坐标，主轴停止。','红灯：接触信号到达，正在锁存坐标。'],
  ['对刀完成 · 结果已确认','Z 轴退回安全高度，测量坐标与刀长补偿值已写入本次仿真记录。','检测完成：坐标锁存成功，刀长补偿已生成。']
 ];
 const prev=window._toolDemoStage||0;
 if(stage!==prev){
  window._toolDemoStage=stage;setDemoLamp(stage===1?'green':stage===2?'amber':stage===3?'red':'green');
  setDemoStage(stage,stageText[stage-1][0],stageText[stage-1][1],stage===4?'已退回安全位':dist.toFixed(2)+' mm',stageText[stage-1][2]);
  setToolSetterState(stage===1?'green':stage===2?'amber':stage===3?'red':'green',stageText[stage-1][2]);
 }
 if(stage===3&&prev!==3){
  const x='-12.438',y='3.216',zz='-86.520';
  const coord=document.getElementById('toolCoord'),offsetSmall=document.getElementById('toolOffset');
  if(coord)coord.textContent='X '+x+'  Y '+y+'  Z '+zz;if(offsetSmall)offsetSmall.textContent='Z补偿 '+zz+' mm';
  ['demoCoordX','demoCoordY','demoCoordZ'].forEach((id,i)=>{const e=document.getElementById(id);if(e)e.textContent=[x,y,zz][i];});
  const off=document.getElementById('demoOffset');if(off)off.textContent=zz+' mm';
  const oh=document.getElementById('demoOffsetHint');if(oh)oh.textContent='仿真刀长补偿 · 已生成记录';
  const event=document.getElementById('toolEvent');if(event)event.textContent='['+new Date().toLocaleTimeString('zh-CN',{hour12:false})+'] 对刀触发已记录：X '+x+' / Y '+y+' / Z '+zz+'。';
  playToolBeep();
 }
 if(stage===4&&prev!==4)finishToolSetterDemo();
}
function startToolSetterDemo(){
 if(toolDemoRunning){toast('对刀演示正在进行');return;}
 if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 toolDemoRunning=true;toolDemoPaused=false;toolDemoElapsed=0;toolDemoLastTick=performance.now();window._toolDemoStage=0;
 const modal=document.getElementById('toolDemoModal');if(modal)modal.classList.add('show');
 if(window.initToolSetter3D)window.initToolSetter3D();
 const btn=document.getElementById('toolDemoBtn');if(btn){btn.disabled=true;btn.textContent='⏳ 对刀演示中';}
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
 if(!toolDemoRunning){toast('请先启动对刀演示');return;}
 toolDemoPaused=!toolDemoPaused;toolDemoLastTick=performance.now();
 const btn=document.getElementById('demoPauseBtn');if(btn)btn.textContent=toolDemoPaused?'▶ 继续':'Ⅱ 暂停';
 const state=document.getElementById('demoMachineState');if(state)state.textContent=toolDemoPaused?'CYCLE PAUSED':'AUTO RUN';
 toast(toolDemoPaused?'仿真已暂停':'仿真继续运行');
}
function resetToolSetterDemo(){
 if(toolDemoLoop){clearInterval(toolDemoLoop);toolDemoLoop=null;}
 toolDemoRunning=false;toolDemoPaused=false;toolDemoElapsed=0;window._toolDemoStage=0;
 const btn=document.getElementById('toolDemoBtn');if(btn){btn.disabled=false;btn.textContent='▶ 启动对刀演示';}
 const restart=document.getElementById('demoRestartBtn');if(restart){restart.disabled=false;restart.textContent='▶ 开始演示';}
 const pause=document.getElementById('demoPauseBtn');if(pause)pause.textContent='Ⅱ 暂停';
 const report=document.getElementById('demoReport');if(report)report.hidden=true;
 setDemoLamp('green');setDemoStage(1,'准备就绪 · 等待启动','机床处于安全待机状态，可开始自动对刀。','8.00 mm','演示数据为模拟值，用于展示对刀流程。');
 demoManualX=-12.438;demoManualY=3.216;demoManualZ=8;updateToolDemoReadout(1,demoManualX,demoManualY,8,8,0);setToolSetterState('green','绿灯：刀尖位于安全接近位置，等待启动。');
 ['demoCoordX','demoCoordY','demoCoordZ'].forEach(id=>{const e=document.getElementById(id);if(e)e.textContent='等待触发';});
 const off=document.getElementById('demoOffset');if(off)off.textContent='等待红灯触发';
 const machine=document.getElementById('demoMachineState');if(machine)machine.textContent='READY';
}

function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.classList.add('show');clearTimeout(window.toastTimer);window.toastTimer=setTimeout(()=>t.classList.remove('show'),1900);}
let device04Ready=false,device04Checking=false,device04Timer=null;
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
setToolSetterState('green','绿灯：刀尖靠近但未触碰对刀面，处于安全接近区间。');
}
function updateDevice04Ready(){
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
      device04Checking=false;device04Ready=true;updateDevice04Ready();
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
function toggleAlarm(){alarmOn=!alarmOn;document.getElementById('alarmBtn').classList.toggle('active',alarmOn);toast(alarmOn?'已展开设备告警：工位04状态待确认':'设备告警提示已收起');}
function runPatrol(){patrolOn=!patrolOn;document.getElementById('patrolBtn').classList.toggle('active',patrolOn);window.dispatchEvent(new CustomEvent('twin-patrol',{detail:patrolOn}));toast(patrolOn?'一键巡检已启动，巡检人员开始移动':'巡检结束，人员返回待命位置');}
let dispatchInProgress=false;
function dispatchTask(){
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
function drawLineChart(id,values,color){const c=document.getElementById(id),ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.strokeStyle='rgba(60,135,151,.25)';ctx.lineWidth=1;for(let y=20;y<h;y+=30){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}const max=Math.max(...values)+10,min=Math.min(...values)-10;ctx.beginPath();values.forEach((v,i)=>{const x=15+i*(w-30)/(values.length-1),y=h-18-(v-min)/(max-min)*(h-38);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});ctx.strokeStyle=color;ctx.lineWidth=3;ctx.shadowColor=color;ctx.shadowBlur=8;ctx.stroke();ctx.shadowBlur=0;values.forEach((v,i)=>{const x=15+i*(w-30)/(values.length-1),y=h-18-(v-min)/(max-min)*(h-38);ctx.beginPath();ctx.arc(x,y,3.5,0,Math.PI*2);ctx.fillStyle='#b9ffff';ctx.fill();});}
function drawBars(id,values){const c=document.getElementById(id),ctx=c.getContext('2d'),w=c.width,h=c.height;ctx.clearRect(0,0,w,h);ctx.font='10px Arial';values.forEach((v,i)=>{const bw=31,gap=23,x=12+i*(bw+gap),bh=v/100*(h-35),y=h-22-bh;ctx.fillStyle='#12bfd2';ctx.shadowColor='#10cddd';ctx.shadowBlur=7;ctx.fillRect(x,y,bw,bh);ctx.shadowBlur=0;ctx.fillStyle='#9edee5';ctx.fillText(v+'%',x,y-5);});}
drawLineChart('loadChart',[38,45,57,53,69,74,66,82,88,73,79],'#22dce8');
drawBars('effChart',[82,91,76,64,88,95,79]);
updateEquipmentCounters();
setInterval(()=>{const rpm=3200+Math.floor(Math.random()*45-22),load=66+Math.floor(Math.random()*6),temp=(36.3+Math.random()*.6).toFixed(1);document.getElementById('rpm').textContent=rpm;document.getElementById('load').textContent=load;document.getElementById('temp').textContent=temp;},1800);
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

components.html(html, height=960, scrolling=False)

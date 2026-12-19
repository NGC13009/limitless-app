package cn.net.limitless;

import java.util.Locale;

/**
 * 构建一小段脚本，为文档设置系统栏和显示挖孔的 padding，并在顶部和底部
 * 留出一点呼吸空间。Activity 采用边到边绘制（位于透明系统栏后方），
 * 因此内容必须避开难以点击的屏幕边缘；额外的顶部/底部边距让开头和末尾的
 * 内容保持舒适可点击。
 *
 * 顶部/底部边距绘制为 body 上的不透明白色边框，而不是额外的 body padding
 * 或原生覆盖层：白色带属于滚动文档的一部分，因此页面一滚动就会随之滚走，
 * 其余浏览区域使用整个屏幕。左/右 inset 仍作为 body padding（不加额外边距）。
 * 顶部白带还会在页面内容上方获得自己的白色遮罩（最大 z-index），
 * 这样从页头向上溢出的站点元素（例如略大的 logo）会被白带遮住，而不是
 * 探入其中；该遮罩绝对定位在文档顶部，因此也会随页面一起滚走。
 *
 * 数值单位为 dp；脚本使用页面当前的视口缩放将其转换为 CSS px，因此没有
 * width=device-width 视口的页面也能得到预期的视觉 inset。原始 body padding
 * 对每个 body 捕获一次，在重新计算 padding 时恢复。
 */
final class PageInsetScript {

    private PageInsetScript() {
    }

    static String build(float leftDp, float topDp, float rightDp, float bottomDp,
                        float windowDp) {
        return String.format(Locale.US,
                "(function(leftDp,topDp,rightDp,bottomDp,windowDp){"
                        + "try{"
                        + "var body=document.body;"
                        + "if(!body)return;"
                        + "var de=document.documentElement;"
                        + "var vw=window.innerWidth||de.clientWidth||windowDp;"
                        + "var k=(windowDp>0&&vw>0)?vw/windowDp:1;"
                        + "var style=document.getElementById('__limitless_app_edge_insets');"
                        + "var state=window.__limitlessAppEdgeInsets;"
                        + "if(!state||state.body!==body){"
                        + "if(style&&style.parentNode){style.parentNode.removeChild(style);}"
                        + "style=null;"
                        + "var cs=getComputedStyle(body);"
                        + "state=window.__limitlessAppEdgeInsets={body:body,"
                        + "left:parseFloat(cs.paddingLeft)||0,"
                        + "top:parseFloat(cs.paddingTop)||0,"
                        + "right:parseFloat(cs.paddingRight)||0,"
                        + "bottom:parseFloat(cs.paddingBottom)||0};"
                        + "}"
                        + "var left=state.left+leftDp*k;"
                        + "var right=state.right+rightDp*k;"
                        + "var top=topDp*k;"
                        + "var bottom=bottomDp*k;"
                        + "if(!style){"
                        + "style=document.createElement('style');"
                        + "style.id='__limitless_app_edge_insets';"
                        + "(document.head||de).appendChild(style);"
                        + "}"
                        + "style.textContent='html{scroll-padding-top:'+top+'px !important;"
                        + "scroll-padding-right:'+(rightDp*k)+'px !important;"
                        + "scroll-padding-bottom:'+bottom+'px !important;"
                        + "scroll-padding-left:'+(leftDp*k)+'px !important;}"
                        + "body{padding-top:'+state.top+'px !important;"
                        + "padding-right:'+right+'px !important;"
                        + "padding-bottom:'+state.bottom+'px !important;"
                        + "padding-left:'+left+'px !important;"
                        + "border-top:'+top+'px solid #ffffff !important;"
                        + "border-bottom:'+bottom+'px solid #ffffff !important;}';"
                        + "body.style.setProperty('padding-top',state.top+'px','important');"
                        + "body.style.setProperty('padding-right',right+'px','important');"
                        + "body.style.setProperty('padding-bottom',state.bottom+'px','important');"
                        + "body.style.setProperty('padding-left',left+'px','important');"
                        + "body.style.setProperty('border-top',top+'px solid #ffffff','important');"
                        + "body.style.setProperty('border-bottom',bottom+'px solid #ffffff','important');"
                        + "var shield=document.getElementById('__limitless_app_top_edge');"
                        + "if(!shield){"
                        + "shield=document.createElement('div');"
                        + "shield.id='__limitless_app_top_edge';"
                        + "shield.setAttribute('aria-hidden','true');"
                        + "de.appendChild(shield);"
                        + "}"
                        + "shield.style.setProperty('position','absolute','important');"
                        + "shield.style.setProperty('top','0','important');"
                        + "shield.style.setProperty('left','0','important');"
                        + "shield.style.setProperty('right','0','important');"
                        + "shield.style.setProperty('height',top+'px','important');"
                        + "shield.style.setProperty('background','#ffffff','important');"
                        + "shield.style.setProperty('z-index','2147483647','important');"
                        + "shield.style.setProperty('margin','0','important');"
                        + "shield.style.setProperty('padding','0','important');"
                        + "shield.style.setProperty('border','0','important');"
                        + "shield.style.setProperty('box-sizing','border-box','important');"
                        + "shield.style.setProperty('display','block','important');"
                        + "}catch(e){}"
                        + "})(%.2f,%.2f,%.2f,%.2f,%.2f);",
                leftDp, topDp, rightDp, bottomDp, windowDp);
    }
}

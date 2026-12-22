package app.c5print;

import android.content.Context;
import android.opengl.GLES20;
import android.opengl.GLSurfaceView;
import android.opengl.Matrix;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

/**
 * Живая голограмма главного экрана (OpenGL ES 2.0): принтер, стол, портал с соплом, док с головками, деталь из файла печати
 * (напечатанное — цветом пластика, остальное — призраком), четыре катушки, «реактор» в полу с дугой хода печати, частицы.
 * Стол опускается и сопло ходит так же, как в печати. Координаты: 1 единица = 100 мм, z вверх, камера смотрит вдоль +y.
 */
final class HoloView extends GLSurfaceView implements GLSurfaceView.Renderer {
    /** Что показать: пишет экран, читает поток рисования. */
    static final class State {
        volatile boolean printing, paused, bad, heating, lost;
        volatile float progress;
        final int[] col = {0xFF556070, 0xFF556070, 0xFF556070, 0xFF556070};
        final boolean[] has = new boolean[4], hot = new boolean[4];
        final float[] level = {0.6f, 0.6f, 0.6f, 0.6f};
        volatile int active = -1;
        volatile float bedHeat, speedK = 1;
    }

    final State st = new State();
    volatile float drag, tilt;                              // поворот пальцем
    volatile float stageTop = 0.12f, stageBottom = 0.55f;    // где на экране стоит сцена (доли высоты)
    volatile boolean small;                                 // открыт раздел: сцена уже, чтобы не задевать цифры по бокам
    volatile boolean calm;                                  // спокойный режим — реже кадры
    volatile LivePrint live;                                // деталь и место печати
    volatile Runnable onFail;
    final float[] anchors = new float[7 * 3];               // экранные точки: 0–3 катушки, 4 стол, 5 сопло, 6 деталь (x, y, размер)
    private final int accent, accent2;

    HoloView(Context c, int accent, int accent2) {
        super(c);
        this.accent = accent; this.accent2 = accent2;
        for (int i = 0; i < 3; i++) { ac[i] = ch(accent, i); ac2[i] = ch(accent2, i); cur[i] = ac[i]; }
        setEGLContextClientVersion(2);
        setEGLConfigChooser(8, 8, 8, 0, 16, 0);
        setPreserveEGLContextOnPause(true);
        setRenderer(this);
        setRenderMode(RENDERMODE_CONTINUOUSLY);
    }

    static float ch(int c, int i) { return ((c >> (16 - 8 * i)) & 255) / 255f; }

    // ------------------------------------------------------------------ шейдеры
    private static final String VL = "attribute vec3 aA; attribute vec3 aB; attribute vec2 aE; attribute vec4 aC; attribute float aK;"
            + "uniform mat4 uP; uniform mat4 uM; uniform vec2 uR; uniform float uW; uniform float uWorld;"
            + "varying float vS; varying float vT; varying float vK; varying vec4 vC; varying float vZ;"
            + "void main(){ vec4 wa=uM*vec4(aA,1.0), wb=uM*vec4(aB,1.0); vec4 a=uP*wa, b=uP*wb;"
            + " vec2 d=(b.xy/b.w-a.xy/a.w)*uR; float l=length(d); d = l>0.0001 ? d/l : vec2(1.0,0.0);"
            + " vec4 p = aE.x<0.5 ? a : b; float w = uW + uWorld*uR.y/p.w;"
            + " vec2 n=vec2(-d.y,d.x)*aE.y + d*(aE.x*2.0-1.0)*0.6;"
            + " p.xy += n*w/uR*p.w; gl_Position=p; vS=aE.y; vT=aE.x; vK=aK; vC=aC; vZ=mix(wa.z,wb.z,aE.x); }";
    private static final String PREC = "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n";
    /** Светящаяся линия: яркая жила, мягкий ореол, бегущий импульс и пробегающая по высоте плоскость сканера. */
    private static final String FL = PREC + "varying float vS; varying float vT; varying float vK; varying vec4 vC; varying float vZ;"
            + "uniform vec4 uC; uniform float uT; uniform float uFlow; uniform float uScan; uniform float uDone;"
            + "void main(){ float s=abs(vS); float g=pow(max(0.0,1.0-s),2.2); float core=1.0-smoothstep(0.10,0.30,s);"
            + " float ph=fract(vK*3.0+vT*0.04-uT*0.22); float pulse=uFlow*smoothstep(0.86,1.0,ph);"
            + " float br=0.78+0.22*sin(uT*2.1+vK*18.0); float sc=1.6*exp(-90.0*(vZ-uScan)*(vZ-uScan));"
            + " float dn = uDone<0.0 ? 1.0 : (vK<=uDone ? 1.35 : 0.16);"
            + " vec3 c=vC.rgb*uC.rgb; float a=vC.a*uC.a*dn*(br+pulse*2.6+sc)*(1.0-smoothstep(3.5,4.7,vZ));"
            + " gl_FragColor=vec4((c*(g*0.55+core*0.9)+vec3(core*0.25*(pulse+sc)))*a,1.0); }";
    /** Нить пластика: круглая в сечении, непрозрачная. */
    private static final String FM = PREC + "varying float vS; varying vec4 vC; varying float vZ; varying float vK; varying float vT; uniform vec4 uC; uniform float uScan; uniform float uT;"
            + "void main(){ float s=vS; float n=sqrt(max(0.0,1.0-s*s*0.85)); float sc=exp(-160.0*(vZ-uScan)*(vZ-uScan));"
            + " vec3 c=vC.rgb*(uScan<-5.0?uC.rgb:vec3(1.0))*(0.30+0.75*n)+vec3(0.22)*pow(n,14.0); gl_FragColor=vec4(c*(0.92+0.08*sin(uT*2.1))+uC.rgb*sc*0.55,1.0); }";
    private static final String VF = "attribute vec3 aA; attribute vec4 aC; uniform mat4 uP; uniform mat4 uM; varying vec4 vC; void main(){ gl_Position=uP*uM*vec4(aA,1.0); vC=aC; }";
    private static final String FF = PREC + "varying vec4 vC; uniform vec4 uC; void main(){ gl_FragColor=vec4(vC.rgb*uC.rgb*vC.a*uC.a,1.0); }";
    private static final String VP = "attribute vec4 aS; uniform mat4 uP; uniform float uT; uniform float uH; varying float vA;"
            + "void main(){ float z=fract(aS.z+uT*(0.03+0.05*aS.w)); float an=aS.x*6.2832+uT*0.12*(aS.w-0.4)+z*1.2; float r=1.75+aS.y*1.5;"
            + " vec4 p=uP*vec4(cos(an)*r,sin(an)*r,z*3.9,1.0); gl_Position=p; gl_PointSize=(0.03+0.05*aS.w)*uH/p.w;"
            + " vA=smoothstep(0.0,0.15,z)*(1.0-smoothstep(0.7,1.0,z))*(0.55+0.45*sin(uT*3.0+aS.x*40.0)); }";
    private static final String FP = PREC + "varying float vA; uniform vec4 uC; void main(){ float d=length(gl_PointCoord-0.5)*2.0; float g=pow(max(0.0,1.0-d),2.0); gl_FragColor=vec4(uC.rgb*g*vA*uC.a,1.0); }";
    private static final String VB = "attribute vec3 aA; varying vec2 vP; void main(){ vP=aA.xy; gl_Position=vec4(aA.xy,0.999,1.0); }";
    /** Фон: глубокий синий, дышащее сияние за принтером, соты, по которым расходятся волны. */
    private static final String FB = PREC + "varying vec2 vP; uniform vec4 uC; uniform vec2 uR; uniform vec2 uO; uniform float uT; uniform float uPulse;"
            + "float hx(vec2 p){ p=abs(p); return max(dot(p,vec2(0.5,0.8660254)),p.x); }"
            + "void main(){ vec2 q=(vP-uO)*vec2(uR.x/uR.y,1.0); float r=length(q);"
            + " vec3 c=mix(vec3(0.030,0.062,0.110),vec3(0.012,0.022,0.040),smoothstep(-0.2,1.3,r));"
            + " c+=uC.rgb*(0.13+0.05*uPulse)*exp(-r*r*5.0);"
            + " vec2 s=vec2(1.0,1.7320508); vec2 u=q*11.0; vec2 a=mod(u,s)-s*0.5, b=mod(u+s*0.5,s)-s*0.5; vec2 g=dot(a,a)<dot(b,b)?a:b;"
            + " float e=smoothstep(0.455,0.495,hx(g)); float w=exp(-14.0*pow(fract(r*0.45-uT*0.09)-0.5,2.0));"
            + " c+=uC.rgb*e*(0.018+0.085*w*exp(-r*1.1)); gl_FragColor=vec4(c,1.0); }";

    private int pl, pm, pf, pp, pb;                         // программы

    private static int prog(String v, String f) {
        int p = GLES20.glCreateProgram();
        for (int k = 0; k < 2; k++) {
            int s = GLES20.glCreateShader(k == 0 ? GLES20.GL_VERTEX_SHADER : GLES20.GL_FRAGMENT_SHADER);
            GLES20.glShaderSource(s, k == 0 ? v : f); GLES20.glCompileShader(s);
            int[] ok = new int[1]; GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, ok, 0);
            if (ok[0] == 0) throw new IllegalStateException("шейдер: " + GLES20.glGetShaderInfoLog(s));
            GLES20.glAttachShader(p, s);
        }
        GLES20.glLinkProgram(p);
        int[] ok = new int[1]; GLES20.glGetProgramiv(p, GLES20.GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("программа: " + GLES20.glGetProgramInfoLog(p));
        return p;
    }

    // ------------------------------------------------------------------ сетки: линия = 6 вершин по 13 чисел
    private static final int LS = 13;

    static final class Lines {
        float[] d = new float[LS * 6 * 64]; int n;           // n — отрезков
        int vbo; boolean dirty = true;
        void add(float ax, float ay, float az, float bx, float by, float bz, float r, float g, float b, float al, float k) {
            if ((n + 1) * LS * 6 > d.length) d = java.util.Arrays.copyOf(d, d.length * 2);
            int o = n * LS * 6;
            for (int i = 0; i < 6; i++) {
                float t = i == 1 || i == 2 || i == 4 ? 1 : 0, s = i == 0 || i == 1 || i == 3 ? -1 : 1;      // 0:(0,-) 1:(1,-) 2:(1,+) 3:(0,-) 4:(1,+) 5:(0,+)
                d[o++] = ax; d[o++] = ay; d[o++] = az; d[o++] = bx; d[o++] = by; d[o++] = bz; d[o++] = t; d[o++] = s;
                d[o++] = r; d[o++] = g; d[o++] = b; d[o++] = al; d[o++] = k;
            }
            n++;
        }
        void w(float ax, float ay, float az, float bx, float by, float bz, float al) { add(ax, ay, az, bx, by, bz, 1, 1, 1, al, (n % 37) / 37f); }
        void circle(float r, float z, int seg, double a0, double a1, float al, boolean frac) {
            for (int i = 0; i < seg; i++) {
                double p = a0 + (a1 - a0) * i / seg, q = a0 + (a1 - a0) * (i + 1) / seg;
                add((float) Math.cos(p) * r, (float) Math.sin(p) * r, z, (float) Math.cos(q) * r, (float) Math.sin(q) * r, z, 1, 1, 1, al, frac ? (i + 1f) / seg : (float) i / seg * 0.33f);
            }
        }
        /** Окружность в плоскости xz (катушка стоит лицом к смотрящему). */
        void disc(float r, float y, int seg, float al) {
            for (int i = 0; i < seg; i++) {
                double p = 2 * Math.PI * i / seg, q = 2 * Math.PI * (i + 1) / seg;
                add((float) Math.cos(p) * r, y, (float) Math.sin(p) * r, (float) Math.cos(q) * r, y, (float) Math.sin(q) * r, 1, 1, 1, al, (float) i / seg * 0.33f);
            }
        }
        void box(float x, float y, float z, float hx, float hy, float hz, float al) {
            for (int i = 0; i < 4; i++) {
                float sx = (i & 1) == 0 ? -1 : 1, sy = (i & 2) == 0 ? -1 : 1;
                w(x - hx, y + sx * hy, z + sy * hz, x + hx, y + sx * hy, z + sy * hz, al);
                w(x + sx * hx, y - hy, z + sy * hz, x + sx * hx, y + hy, z + sy * hz, al);
                w(x + sx * hx, y + sy * hy, z - hz, x + sx * hx, y + sy * hy, z + hz, al);
            }
        }
        void upload() {
            if (!dirty || n == 0) return;
            if (vbo == 0) { int[] b = new int[1]; GLES20.glGenBuffers(1, b, 0); vbo = b[0]; }
            FloatBuffer f = buf(d, n * LS * 6);
            GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, vbo);
            GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER, n * LS * 6 * 4, f, GLES20.GL_STATIC_DRAW);
            dirty = false;
        }
    }

    static FloatBuffer buf(float[] d, int n) {
        FloatBuffer f = ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer();
        f.put(d, 0, n); f.position(0); return f;
    }

    private final Lines frame = new Lines(), bed = new Lines(), ringA = new Lines(), ringB = new Lines(), ringC = new Lines(), arc = new Lines(),
            rails = new Lines(), beam = new Lines(), head = new Lines(), rim = new Lines(), coil = new Lines(), core = new Lines(), scan = new Lines();
    private volatile Lines model, modelNew;
    private volatile float modelH;
    private volatile int[] modelIdx = new int[0];             // исходный номер нити для каждого отрезка сетки
    private FloatBuffer quad, plate, fan, seeds;
    private static final int NP = 170;
    static final float NZ = 3.02f;                            // высота кончика сопла

    private void build() {
        // корпус: стойки, верх, низ, двойные линии, скобки на углах
        frame.box(0, 0, 1.75f, 1.62f, 1.62f, 1.75f, 0.85f);
        frame.box(0, 0, 0.16f, 1.62f, 1.62f, 0.16f, 0.40f);
        frame.box(0, 0, 3.42f, 1.54f, 1.54f, 0.02f, 0.35f);
        for (int i = 0; i < 4; i++) {
            float sx = (i & 1) == 0 ? -1 : 1, sy = (i & 2) == 0 ? -1 : 1;
            frame.w(sx * 1.52f, sy * 1.52f, 0.32f, sx * 1.52f, sy * 1.52f, 3.4f, 0.35f);
            for (float z : new float[]{-0.02f, 3.52f}) {
                float up = z < 1 ? 0.34f : -0.34f;
                frame.w(sx * 1.70f, sy * 1.70f, z, sx * 1.34f, sy * 1.70f, z, 1.3f);
                frame.w(sx * 1.70f, sy * 1.70f, z, sx * 1.70f, sy * 1.34f, z, 1.3f);
                frame.w(sx * 1.70f, sy * 1.70f, z, sx * 1.70f, sy * 1.70f, z + up, 1.3f);
            }
        }
        float y = -1.63f;                                    // дверца и экран на корпусе
        frame.w(-1.30f, y, 0.45f, 1.30f, y, 0.45f, 0.30f); frame.w(1.30f, y, 0.45f, 1.30f, y, 3.2f, 0.30f); frame.w(1.30f, y, 3.2f, -1.30f, y, 3.2f, 0.30f); frame.w(-1.30f, y, 3.2f, -1.30f, y, 0.45f, 0.30f);
        frame.w(1.16f, y, 1.6f, 1.16f, y, 2.1f, 1.0f);
        frame.w(0.7f, y, 0.06f, 1.4f, y, 0.06f, 0.7f); frame.w(1.4f, y, 0.06f, 1.4f, y, 0.26f, 0.7f); frame.w(1.4f, y, 0.26f, 0.7f, y, 0.26f, 0.7f); frame.w(0.7f, y, 0.26f, 0.7f, y, 0.06f, 0.7f);
        // стол: сетка 256 × 256
        for (int i = 0; i <= 16; i++) {
            float v = -1.28f + 0.16f * i; boolean e = i == 0 || i == 16;
            bed.w(v, -1.28f, 0, v, 1.28f, 0, e ? 1.0f : 0.20f); bed.w(-1.28f, v, 0, 1.28f, v, 0, e ? 1.0f : 0.20f);
        }
        for (int i = 0; i < 4; i++) { float sx = (i & 1) == 0 ? -1 : 1, sy = (i & 2) == 0 ? -1 : 1; bed.w(sx * 1.28f, sy * 1.28f, 0, sx * 1.28f, sy * 1.28f, -0.09f, 0.7f); }
        bed.w(-1.28f, -1.28f, -0.09f, 1.28f, -1.28f, -0.09f, 0.6f); bed.w(-1.28f, 1.28f, -0.09f, 1.28f, 1.28f, -0.09f, 0.4f);
        // «реактор» в полу: шкала, дуги, дуга хода печати
        for (int i = 0; i < 120; i++) {
            double a = Math.PI * 2 * i / 120; boolean m = i % 10 == 0; float r0 = 2.42f, r1 = m ? 2.62f : 2.50f;
            ringA.add((float) Math.cos(a) * r0, (float) Math.sin(a) * r0, 0, (float) Math.cos(a) * r1, (float) Math.sin(a) * r1, 0, 1, 1, 1, m ? 1.0f : 0.42f, i / 120f);
        }
        ringA.circle(2.70f, 0, 96, 0, Math.PI * 2, 0.28f, false);
        for (int i = 0; i < 3; i++) { double a = Math.PI * 2 * i / 3; ringB.circle(2.86f, 0, 22, a, a + 1.25, 1.0f, false); ringB.circle(2.93f, 0, 9, a + 0.2, a + 0.6, 0.7f, false); }
        for (int i = 0; i < 5; i++) { double a = Math.PI * 2 * i / 5; ringC.circle(1.98f, 0, 12, a, a + 0.8, 0.75f, false); ringC.circle(1.88f, 0, 4, a + 0.5, a + 0.75, 1.0f, false); }
        arc.circle(2.24f, 0.01f, 140, Math.PI / 2, Math.PI / 2 - Math.PI * 2, 1.0f, true);
        // портал: рельсы вдоль y и балка вдоль x
        for (float x : new float[]{-1.5f, 1.5f}) rails.w(x, -1.5f, 3.22f, x, 1.5f, 3.22f, 0.7f);
        for (float o : new float[]{-0.07f, 0.07f}) { beam.w(-1.5f, o, 0.20f, 1.5f, o, 0.20f, 0.9f); beam.w(-1.5f, o, 0.28f, 1.5f, o, 0.28f, 0.45f); }
        for (float x : new float[]{-1.5f, 1.5f}) beam.box(x, 0, 0.24f, 0.07f, 0.11f, 0.06f, 0.8f);
        // головка: корпус и конус сопла (кончик в нуле)
        head.box(0, 0, 0.33f, 0.13f, 0.11f, 0.17f, 0.95f);
        for (int i = 0; i < 6; i++) { double a = Math.PI * i / 3, b = Math.PI * (i + 1) / 3; float r = 0.075f;
            head.w((float) Math.cos(a) * r, (float) Math.sin(a) * r, 0.16f, 0, 0, 0, 0.8f); head.w((float) Math.cos(a) * r, (float) Math.sin(a) * r, 0.16f, (float) Math.cos(b) * r, (float) Math.sin(b) * r, 0.16f, 0.9f); }
        // катушка: щёки, спицы, ступица; намотка — отдельно (цвет и толщина по остатку)
        for (float s : new float[]{-0.13f, 0.13f}) { rim.disc(0.46f, s, 40, 0.85f); rim.disc(0.13f, s, 16, 0.7f);
            for (int i = 0; i < 6; i++) { double a = Math.PI * i / 3; rim.w((float) Math.cos(a) * 0.13f, s, (float) Math.sin(a) * 0.13f, (float) Math.cos(a) * 0.46f, s, (float) Math.sin(a) * 0.46f, 0.45f); } }
        for (int i = 0; i < 9; i++) coil.disc(1f, -0.10f + 0.025f * i, 40, 1f);
        // ядро — когда детали нет: шар из колец и икосаэдр
        for (int k = 0; k < 5; k++) { float z = -0.5f + 0.25f * k; core.circle((float) Math.sqrt(0.49 - z * z), z, 40, 0, Math.PI * 2, 0.35f, false); }
        for (int k = 0; k < 6; k++) { double a = Math.PI * k / 6; for (int i = 0; i < 40; i++) { double p = 2 * Math.PI * i / 40, q = 2 * Math.PI * (i + 1) / 40;
            core.add((float) (Math.cos(p) * Math.cos(a) * 0.7), (float) (Math.cos(p) * Math.sin(a) * 0.7), (float) Math.sin(p) * 0.7f, (float) (Math.cos(q) * Math.cos(a) * 0.7), (float) (Math.cos(q) * Math.sin(a) * 0.7), (float) Math.sin(q) * 0.7f, 1, 1, 1, 0.35f, i / 40f * 0.33f); } }
        float f = 1.618034f, ic = 0.42f / 1.9f; float[][] v = {{0, 1, f}, {0, 1, -f}, {0, -1, f}, {0, -1, -f}, {1, f, 0}, {1, -f, 0}, {-1, f, 0}, {-1, -f, 0}, {f, 0, 1}, {f, 0, -1}, {-f, 0, 1}, {-f, 0, -1}};
        for (int i = 0; i < 12; i++) for (int j = i + 1; j < 12; j++) { float dx = v[i][0] - v[j][0], dy = v[i][1] - v[j][1], dz = v[i][2] - v[j][2];
            if (dx * dx + dy * dy + dz * dz < 4.1f) core.w(v[i][0] * ic, v[i][1] * ic, v[i][2] * ic, v[j][0] * ic, v[j][1] * ic, v[j][2] * ic, 1.2f); }
        // рамка сканера
        scan.box(0, 0, 0, 1.46f, 1.46f, 0.0f, 0.5f);

        quad = buf(new float[]{-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0}, 12);
        float[] pq = {-1.28f, -1.28f, 1.28f, -1.28f, 1.28f, 1.28f, -1.28f, -1.28f, 1.28f, 1.28f, -1.28f, 1.28f}, pv = new float[6 * 7];
        for (int i = 0; i < 6; i++) { pv[i * 7] = pq[i * 2]; pv[i * 7 + 1] = pq[i * 2 + 1]; pv[i * 7 + 2] = -0.004f; pv[i * 7 + 3] = pv[i * 7 + 4] = pv[i * 7 + 5] = 1; pv[i * 7 + 6] = 1; }
        plate = buf(pv, pv.length);
        float[] fv = new float[24 * 3 * 7];                   // луч радара: веер с затуханием
        for (int i = 0; i < 24; i++) for (int k = 0; k < 3; k++) { double a = (i + (k == 2 ? 1 : 0)) * 0.045; float r = k == 0 ? 0 : 2.4f; int o = (i * 3 + k) * 7;
            fv[o] = (float) Math.cos(a) * r; fv[o + 1] = (float) Math.sin(a) * r; fv[o + 2] = -0.01f; fv[o + 3] = fv[o + 4] = fv[o + 5] = 1; fv[o + 6] = (i + (k == 2 ? 1 : 0)) / 24f; }
        fan = buf(fv, fv.length);
        java.util.Random rn = new java.util.Random(7); float[] sd = new float[NP * 4]; for (int i = 0; i < sd.length; i++) sd[i] = rn.nextFloat();
        seeds = buf(sd, sd.length);
    }

    /** Деталь из файла печати: прореживается до cap нитей; цвета — пластик слотов. Вызывать не из потока экрана. */
    void setModel(LivePrint p, int[] colors, int cap) {
        if (p == null || p.n == 0) { live = null; modelIdx = new int[0]; modelNew = new Lines(); return; }
        Lines m = new Lines(); int stp = Math.max(1, (int) Math.ceil(p.n / (double) cap)); int[] ix = new int[p.n / stp + 1]; int k = 0;
        m.d = new float[(p.n / stp + 1) * LS * 6];
        for (int i = 0; i < p.n; i += stp) {
            int o = i * 6; float ax = p.seg[o], ay = p.seg[o + 1], bx = p.seg[o + 2], by = p.seg[o + 3], z = p.seg[o + 4], r = p.seg[o + 5];
            int e = i; if (r <= 0 && stp > 1) {                 // прореживание: соседние нити одной цепочки — одной хордой, без дыр
                while (e + 1 < Math.min(p.n, i + stp) && p.lay[e + 1] == p.lay[i] && p.tool[e + 1] == p.tool[i] && p.seg[(e + 1) * 6 + 5] <= 0
                        && Math.abs(p.seg[(e + 1) * 6] - p.seg[e * 6 + 2]) < 3 && Math.abs(p.seg[(e + 1) * 6 + 1] - p.seg[e * 6 + 3]) < 3) e++;
                bx = p.seg[e * 6 + 2]; by = p.seg[e * 6 + 3];
            }
            int c = lift(colors[Math.max(0, Math.min(3, p.tool[i]))]);
            double dx = bx - ax, dy = by - ay, l = Math.hypot(dx, dy);
            float lam = l > 1e-6 ? 0.62f + 0.38f * (float) Math.abs((dy * 0.55 - dx * 0.83) / l) : 0.9f;
            if ((p.lay[i] & 1) == 1) lam *= 0.90f;
            float dz = r > 0 ? r / 100 : 0;
            m.add((ax - 128) / 100, (ay - 128) / 100, z / 100 - dz, (bx - 128) / 100 + (l < 1e-6 ? 0.004f : 0), (by - 128) / 100, z / 100, ch(c, 0) * lam, ch(c, 1) * lam, ch(c, 2) * lam, 1, (float) i / p.n);
            ix[k++] = i;
        }
        modelH = p.zMax / 100f; modelIdx = java.util.Arrays.copyOf(ix, k); live = p; modelNew = m;
    }

    /** Чёрный и тёмный пластик на тёмном фоне не виден — приподнять до графитового. */
    static int lift(int c) {
        int r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255, mx = Math.max(r, Math.max(g, b));
        return mx >= 96 ? c : 0xFF000000 | (r + 66 - r / 2) << 16 | (g + 74 - g / 2) << 8 | (b + 88 - b / 2);
    }

    // ------------------------------------------------------------------ кадр
    private int w = 1, h = 1; private long t0, lastNs; private float T;
    private final float[] ac = new float[3], ac2 = new float[3], cur = new float[3];
    private final float[] proj = new float[16], view = new float[16], vp = new float[16], M = new float[16], S = new float[16], tmp = new float[16], v4 = new float[4], o4 = new float[4];
    private float az = 0.6f, elv = 17, top = -1, bot, bedZ = 0.5f, nx, ny, shownP, doneF = -1, spin;
    private final float[] lvl = {0, 0, 0, 0};

    @Override public void onSurfaceCreated(GL10 g, EGLConfig c) {
        try {
            java.util.Arrays.fill(locs, null); pl = prog(VL, FL); pm = prog(VL, FM); pf = prog(VF, FF); pp = prog(VP, FP); pb = prog(VB, FB);
            if (frame.n == 0) build();
            for (Lines l : new Lines[]{frame, bed, ringA, ringB, ringC, arc, rails, beam, head, rim, coil, core, scan}) { l.vbo = 0; l.dirty = true; }
            Lines m = model; if (m != null) { m.vbo = 0; m.dirty = true; }
            t0 = System.nanoTime(); lastNs = t0;
        } catch (Throwable e) { fail(); }
    }

    private boolean failed;
    private void fail() { failed = true; Runnable r = onFail; if (r != null) post(r); }

    @Override public void onSurfaceChanged(GL10 g, int w, int h) { this.w = w; this.h = h; GLES20.glViewport(0, 0, w, h); }

    @Override public void onDrawFrame(GL10 g) {
        if (failed) return;
        try {
            long now = System.nanoTime(), left = (calm ? 80_000_000L : 30_000_000L) - (now - lastNs);
            if (left > 1_000_000L) { try { Thread.sleep(left / 1_000_000L); } catch (InterruptedException ignored) { } now = System.nanoTime(); }
            float dt = Math.min(0.5f, (now - lastNs) / 1e9f); lastNs = now; T = ((now - t0) / 1000000L % 3_000_000L) / 1000f;
            draw(dt);
        } catch (Throwable e) { fail(); }
    }

    private static float ease(float a, float b, float k) { return a + (b - a) * Math.min(1, k); }

    private void draw(float dt) {
        State s = st;
        // плавные величины
        if (top < 0) { top = stageTop; bot = stageBottom; }
        top = ease(top, stageTop, dt * 6); bot = ease(bot, stageBottom, dt * 6);
        float[] want = s.bad ? new float[]{1f, 0.25f, 0.36f} : s.paused ? new float[]{1f, 0.70f, 0.22f} : s.lost ? new float[]{0.34f, 0.46f, 0.58f} : ac;
        for (int i = 0; i < 3; i++) cur[i] = ease(cur[i], want[i], dt * 3);
        shownP = ease(shownP, s.printing ? s.progress : 0, dt * 2);
        az += dt * (s.printing && !s.paused ? 0.10f : 0.16f); spin += dt * (s.printing && !s.paused ? 1.1f : 0.12f);
        Lines nw = modelNew;
        if (nw != null) { modelNew = null; if (model != null && model.vbo != 0) GLES20.glDeleteBuffers(1, new int[]{model.vbo}, 0); model = nw; doneF = -1; }
        Lines m = model; LivePrint lp = live; int mn = m == null ? 0 : m.n, done = mn;
        float pz = modelH, tx = 0.9f * (float) Math.sin(T * 0.35), ty = 0.7f * (float) Math.cos(T * 0.27);
        if (lp != null && mn > 0 && s.printing) {
            int tg = lp.live ? lp.target() : (int) (lp.n * s.progress); if (s.heating) tg = 0;
            boolean snap = doneF < 0;                          // только открыли — сразу на своё место, без долгого пролёта
            doneF = doneF < 0 ? tg : ease(doneF, tg, dt * 3);
            int raw = Math.max(0, Math.min(lp.n - 1, Math.round(doneF)));
            int q = java.util.Arrays.binarySearch(modelIdx, raw); done = Math.max(0, Math.min(mn, q >= 0 ? q : -q - 1)); if (tg == 0) done = 0;
            tx = (lp.seg[raw * 6 + 2] - 128) / 100; ty = (lp.seg[raw * 6 + 3] - 128) / 100; pz = done == 0 ? 0 : (lp.seg[raw * 6 + 4]) / 100;
            if (snap) { nx = tx; ny = ty; bedZ = Math.max(0.36f, NZ - pz); }
        } else doneF = -1;
        nx = ease(nx, tx, dt * (s.printing ? 9 : 2)); ny = ease(ny, ty, dt * (s.printing ? 9 : 2));
        float wantBed = s.printing ? NZ - pz : Math.min(0.55f, NZ - pz); wantBed = Math.max(0.36f, wantBed); bedZ = ease(bedZ, wantBed, dt * 2.5f);

        // камера
        float sh = Math.max(0.05f, bot - top), asp = w / (sh * h), el = (float) Math.toRadians(Math.max(4, Math.min(60, elv + tilt)));
        float dist = Math.max(10.6f, 2.55f + 11.3f / Math.max(0.35f, asp * (small ? 0.62f : 1))) * (1 + 0.006f * (float) Math.sin(T * 0.8)), zc = 1.42f;
        Matrix.perspectiveM(proj, 0, 27, asp, 2, 60);
        Matrix.setLookAtM(view, 0, 0, -dist * (float) Math.cos(el), zc + dist * (float) Math.sin(el), 0, 0, zc, 0, 0, 1);
        Matrix.multiplyMM(tmp, 0, proj, 0, view, 0);
        Matrix.setIdentityM(S, 0); S[5] = sh; S[13] = 1 - (top + bot);                 // сцена — в своей полосе экрана
        Matrix.multiplyMM(vp, 0, S, 0, tmp, 0);
        float a = az + drag, pulse = 0.5f + 0.5f * (float) Math.sin(T * 2.1), sz = 0.2f + 3.2f * (0.5f + 0.5f * (float) Math.sin(T * 0.55));

        GLES20.glClearColor(0.012f, 0.022f, 0.040f, 1); GLES20.glDepthMask(true);
        GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT | GLES20.GL_DEPTH_BUFFER_BIT);
        // фон
        GLES20.glDisable(GLES20.GL_DEPTH_TEST); GLES20.glDisable(GLES20.GL_BLEND); GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, 0);
        GLES20.glUseProgram(pb); GLES20.glUniform4f(u(pb, "uC"), cur[0], cur[1], cur[2], 1); GLES20.glUniform2f(u(pb, "uR"), w, h); GLES20.glUniform2f(u(pb, "uO"), 0, 1 - (top + bot));
        GLES20.glUniform1f(u(pb, "uT"), T); GLES20.glUniform1f(u(pb, "uPulse"), pulse);
        int la = u(pb, "aA"); GLES20.glEnableVertexAttribArray(la); GLES20.glVertexAttribPointer(la, 3, GLES20.GL_FLOAT, false, 0, quad);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4); GLES20.glDisableVertexAttribArray(la);

        // деталь: напечатанное — плотно, с глубиной
        GLES20.glEnable(GLES20.GL_DEPTH_TEST); GLES20.glDepthFunc(GLES20.GL_LEQUAL);
        base(a, 0, 0, bedZ);
        if (mn > 0 && done > 0) { m.upload(); lines(pm, m, 0, done, 0.8f, 0.010f, cur, 1, 0, sz, -1); }
        // намотка катушек — плотная, своим цветом (в свечении цвет выгорал в белый)
        for (int i = 0; i < 4; i++) {
            lvl[i] = ease(lvl[i], s.has[i] ? 0.17f + 0.25f * Math.max(0, Math.min(1, s.level[i])) : 0, dt * 2);
            if (lvl[i] <= 0.02f) continue;
            int c = lift(s.col[i]); float[] tc = {ch(c, 0), ch(c, 1), ch(c, 2)}; spool(i);
            for (float q = 0.17f; q <= lvl[i] + 0.001f; q += 0.045f) {
                System.arraycopy(M, 0, tmp, 0, 16); Matrix.scaleM(M, 0, q, 1, q); lines(pm, up(coil), 0, coil.n, 0.6f, 0.017f, tc, 1, 0, -9, -1); System.arraycopy(tmp, 0, M, 0, 16); }
        }
        GLES20.glDepthMask(false); GLES20.glEnable(GLES20.GL_BLEND); GLES20.glBlendFunc(GLES20.GL_ONE, GLES20.GL_ONE);
        float px = Math.max(1.1f, h / 620f * (float) Math.sqrt(Math.min(1, sh / 0.55f)));                 // толщина ореола в точках экрана
        base(a, 0, 0, bedZ);                                  // дальше снова деталь: матрицу сбили катушки
        if (mn > 0 && done < mn) { m.upload(); lines(pl, m, done, mn - done, 1.0f, 0.004f, cur, Math.min(0.5f, 2600f / mn) * (0.7f + 0.3f * pulse), 0, sz, -1); }
        if (mn > 0 && s.printing && done > 4) { int k = Math.max(4, Math.min(260, done / 25)); lines(pl, m, done - k, k, px * 1.4f, 0.012f, new float[]{1f, 0.72f, 0.45f}, 0.55f + 0.45f * pulse, 1, sz, -1); }   // свежая нить горит
        if (mn == 0) { base(a * -1.3f, 0, 0, 1.75f); Matrix.rotateM(M, 0, 20 + T * 9 % 360, 1, 0, 0); float q = 1 + 0.05f * pulse; Matrix.scaleM(M, 0, q, q, q); draw(core, px * 2.2f, cur, 0.8f, 1, sz); }

        // пол
        base(a + T * 0.05f, 0, 0, 0); draw(ringA, px * 2, cur, 0.75f, 1, -9);
        base(-T * 0.22f, 0, 0, 0); draw(ringB, px * 3, cur, 0.75f, 1, -9);
        base(T * 0.35f, 0, 0, 0); draw(ringC, px * 2.4f, ac2, 0.9f, 1, -9);
        base(0, 0, 0, 0); lines(pl, up(arc), 0, arc.n, px * 4.5f, 0, cur, s.printing ? 1.0f : 0.5f, 1, -9, s.printing ? shownP : 0);
        base(-T * 0.8f, 0, 0, 0); fill(fan, 72, cur, 0.10f);

        // принтер
        base(a, 0, 0, 0); draw(frame, px * 2.4f, cur, 0.80f, 1, sz); draw(rails, px * 2, cur, 0.7f, 1, sz);
        base(a, 0, 0, sz); draw(scan, px * 1.6f, cur, 0.35f, 1, -9);
        float bh = s.bedHeat; float[] bc = {cur[0] * (1 - bh) + bh, cur[1] * (1 - bh) + 0.45f * bh, cur[2] * (1 - bh) + 0.15f * bh};
        base(a, 0, 0, bedZ); draw(bed, px * 2, bc, 0.75f, 1, -9); fill(plate, 6, bc, 0.05f + 0.05f * pulse * (0.3f + bh));
        base(a, 0, ny, NZ); draw(beam, px * 2, cur, 0.8f, 1, -9);
        for (int i = 0; i < 4; i++) {
            int c = lift(s.col[i]); float[] tc = {ch(c, 0), ch(c, 1), ch(c, 2)}; boolean act = i == s.active;
            if (act || (s.active < 0 && i == 0)) base(a, nx, ny, NZ); else base(a, -1.05f + 0.7f * i, 1.36f, NZ);
            draw(head, px * (act ? 2.8f : 1.8f), s.has[i] ? tc : cur, act ? 1.3f : s.hot[i] ? 0.8f + 0.5f * pulse : 0.45f, 1, -9);
        }
        // катушки: стоят перед принтером лицом к вам, рабочая крутится
        for (int i = 0; i < 4; i++) {
            boolean act = i == s.active && s.printing && !s.paused; spool(i);
            int c = lift(s.col[i]); float[] tc = {ch(c, 0), ch(c, 1), ch(c, 2)};
            draw(rim, px * 2, s.has[i] ? new float[]{(cur[0] + tc[0]) / 2, (cur[1] + tc[1]) / 2, (cur[2] + tc[2]) / 2} : cur, s.has[i] ? (act ? 1.1f + 0.3f * pulse : 0.75f) : 0.3f, 1, -9);
        }
        // частицы и искра у сопла
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, 0);
        GLES20.glUseProgram(pp); GLES20.glUniformMatrix4fv(u(pp, "uP"), 1, false, vp, 0); GLES20.glUniform1f(u(pp, "uT"), T); GLES20.glUniform1f(u(pp, "uH"), h * sh * 2);
        GLES20.glUniform4f(u(pp, "uC"), cur[0], cur[1], cur[2], 0.8f);
        int ls = u(pp, "aS"); GLES20.glEnableVertexAttribArray(ls); GLES20.glVertexAttribPointer(ls, 4, GLES20.GL_FLOAT, false, 0, seeds);
        GLES20.glDrawArrays(GLES20.GL_POINTS, 0, NP); GLES20.glDisableVertexAttribArray(ls);

        // экранные точки для подписей и нажатий
        for (int i = 0; i < 4; i++) { Matrix.setIdentityM(M, 0); anchor(i, sx(i), -2.55f, 0.42f, 0.55f); }
        base(a, 0, 0, 0); anchor(4, 0, 0, bedZ, 1.3f); anchor(5, nx, ny, NZ, 0.3f); anchor(6, 0, 0, bedZ + Math.max(0.3f, modelH / 2), Math.max(0.5f, modelH / 2));
    }

    private void spool(int i) {
        boolean act = i == st.active && st.printing && !st.paused;
        Matrix.setIdentityM(M, 0); Matrix.translateM(M, 0, sx(i), -2.55f, 0.42f); Matrix.rotateM(M, 0, 14 * (float) Math.sin(T * 0.6 + i), 0, 0, 1);
        Matrix.rotateM(M, 0, act ? spin * 57.3f % 360 : i * 20, 0, 1, 0);
    }

    private static float sx(int i) { return -1.95f + 1.30f * i; }

    private void anchor(int i, float x, float y, float z, float r) {
        v4[0] = x; v4[1] = y; v4[2] = z; v4[3] = 1; Matrix.multiplyMV(o4, 0, M, 0, v4, 0); System.arraycopy(o4, 0, v4, 0, 4); Matrix.multiplyMV(o4, 0, vp, 0, v4, 0);
        synchronized (anchors) { anchors[i * 3] = (o4[0] / o4[3] * 0.5f + 0.5f); anchors[i * 3 + 1] = 0.5f - o4[1] / o4[3] * 0.5f; anchors[i * 3 + 2] = r * proj[5] * (bot - top) / o4[3] * 0.5f; }
    }

    private void base(float a, float x, float y, float z) { Matrix.setIdentityM(M, 0); Matrix.rotateM(M, 0, a * 57.29578f % 360, 0, 0, 1); Matrix.translateM(M, 0, x, y, z); }

    private final java.util.HashMap<String, Integer>[] locs = new java.util.HashMap[64];
    /** Адреса переменных шейдера — запоминаются: спрашивать их у драйвера каждый кадр дорого. */
    private int u(int p, String n) {
        java.util.HashMap<String, Integer> m = locs[p & 63]; if (m == null) locs[p & 63] = m = new java.util.HashMap<>();
        Integer v = m.get(n); if (v == null) m.put(n, v = n.charAt(0) == 'a' ? GLES20.glGetAttribLocation(p, n) : GLES20.glGetUniformLocation(p, n)); return v;
    }

    private Lines up(Lines l) { l.upload(); return l; }
    private void draw(Lines l, float wpx, float[] c, float al, float flow, float scan) { lines(pl, up(l), 0, l.n, wpx, 0.004f, c, al, flow, scan, -1); }

    private static final String[] AT = {"aA", "aB", "aE", "aC", "aK"}; private static final int[] AN = {3, 3, 2, 4, 1}, AO = {0, 3, 6, 8, 12};

    private void lines(int p, Lines l, int from, int cnt, float wpx, float world, float[] c, float al, float flow, float scan, float done) {
        if (cnt <= 0) return;
        GLES20.glUseProgram(p); GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, l.vbo);
        GLES20.glUniformMatrix4fv(u(p, "uP"), 1, false, vp, 0); GLES20.glUniformMatrix4fv(u(p, "uM"), 1, false, M, 0);
        GLES20.glUniform2f(u(p, "uR"), w, h); GLES20.glUniform1f(u(p, "uW"), wpx * 2); GLES20.glUniform1f(u(p, "uWorld"), world * proj[5] * (bot - top));
        GLES20.glUniform4f(u(p, "uC"), c[0], c[1], c[2], al); GLES20.glUniform1f(u(p, "uT"), T); GLES20.glUniform1f(u(p, "uFlow"), flow);
        GLES20.glUniform1f(u(p, "uScan"), scan); GLES20.glUniform1f(u(p, "uDone"), done);
        int[] at = new int[5];
        for (int i = 0; i < 5; i++) { at[i] = u(p, AT[i]); if (at[i] < 0) continue; GLES20.glEnableVertexAttribArray(at[i]); GLES20.glVertexAttribPointer(at[i], AN[i], GLES20.GL_FLOAT, false, LS * 4, AO[i] * 4); }
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, from * 6, cnt * 6);
        for (int i = 0; i < 5; i++) if (at[i] >= 0) GLES20.glDisableVertexAttribArray(at[i]);
    }

    private void fill(FloatBuffer b, int n, float[] c, float al) {
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER, 0); GLES20.glUseProgram(pf);
        GLES20.glUniformMatrix4fv(u(pf, "uP"), 1, false, vp, 0); GLES20.glUniformMatrix4fv(u(pf, "uM"), 1, false, M, 0); GLES20.glUniform4f(u(pf, "uC"), c[0], c[1], c[2], al);
        int a = u(pf, "aA"), k = u(pf, "aC");
        b.position(0); GLES20.glEnableVertexAttribArray(a); GLES20.glVertexAttribPointer(a, 3, GLES20.GL_FLOAT, false, 28, b);
        FloatBuffer b2 = b.duplicate(); b2.position(3); GLES20.glEnableVertexAttribArray(k); GLES20.glVertexAttribPointer(k, 4, GLES20.GL_FLOAT, false, 28, b2);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, n); GLES20.glDisableVertexAttribArray(a); GLES20.glDisableVertexAttribArray(k);
    }
}

<script lang="ts">
    let {
        width = '100%',
        height = '1rem',
        rounded = '.375rem',
        class: className = ''
    }: {
        width?: string;
        height?: string;
        rounded?: string;
        class?: string;
    } = $props()
</script>

<div class="skeleton {className}" style:width style:height style:border-radius={rounded} aria-hidden="true">

</div>

<style>
    .skeleton {
        background: linear-gradient(
                90deg,
                rgba(128, 128, 128, 0.16) 25%,
                rgba(128, 128, 128, 0.3) 50%,
                rgba(128, 128, 128, 0.16) 75%
        );
        background-size: 200% 100%;
        animation: shimmer 1.4s ease-in-out infinite;
    }

    @keyframes shimmer {
        0% { background-position: 200% 0; }
        100% { background-position: -200% 0; }
    }

    @media (prefers-reduced-motion: reduce) {
        .skeleton {
            animation: none;
        }
    }
</style>
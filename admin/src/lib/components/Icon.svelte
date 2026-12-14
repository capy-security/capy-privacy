<script lang="ts">
	import { getIcon, type IconName } from '$lib/icons';

	interface Props {
		name: IconName;
		class?: string;
	}

	let { name, class: className = 'h-5 w-5' }: Props = $props();
</script>

<svg
	class={className}
	fill="none"
	stroke="currentColor"
	viewBox="0 0 24 24"
	aria-hidden="true"
	xmlns="http://www.w3.org/2000/svg"
>
	<path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.75" d={getIcon(name)} />
</svg>
